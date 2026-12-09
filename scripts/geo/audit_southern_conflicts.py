"""Unique southern source footprint conflicts, frozen to installed source hashes.
All mapped shapes are retained. This reports source/model evidence, not physical
misplacement, driving permission or a survey of the built environment.
"""
import json,hashlib,time
from collections import Counter
from pathlib import Path
from shapely.geometry import shape,box,mapping
from shapely.ops import transform,unary_union
from shapely.strtree import STRtree
from pipeline_scope import ROOT,PROJECT,settings
from pyproj import Transformer
from footprint_conflicts import road_at_grade,width_provenance,classify_pair,width

read=lambda p:json.loads(p.read_text())
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()

def main():
 start=time.monotonic();c=settings();assert not c['candidate'];M=c['source'];O=ROOT/'data/chennai/validation/southern-conflicts';O.mkdir(parents=True,exist_ok=True);manifest=ROOT/'public/world/manifest.json';baseline=sha(manifest)
 core=transform(PROJECT.transform,box(80.18,12.9,80.32,13.12));scope=c['scope'].difference(core);inverse=Transformer.from_crs(32644,4326,always_xy=True).transform;catalogue=read(M/'runtime-catalogue.json');sources={}
 for layer in ['roads','buildings','water']:
  sources[layer]=sha(M/f'{layer}.geojson');assert sources[layer]==catalogue['layers'][layer]['merged_sha256']
 road_scope=scope.buffer(25)
 def load(layer):
  selected=[]
  for f in read(M/f'{layer}.geojson')['features']:
   g=transform(PROJECT.transform,shape(f['geometry']))
   if not g.is_valid:raise ValueError(f'Invalid source geometry requires explicit review: {layer}/{f["id"]}')
   # Nearby road widths can enter the region from a centreline just outside it.
   if g.intersects(road_scope if layer=='roads' else scope):selected.append((f,g))
  return selected
 roads=load('roads');buildings=load('buildings');waters=load('water');surfaces=[];ground=[];excluded=Counter()
 for f,line in roads:
  p=f['properties']
  if not road_at_grade(p):excluded['bridge:'+str(p['bridge']) if p.get('bridge') not in [None,'no'] else 'tunnel:'+str(p['tunnel']) if p.get('tunnel') not in [None,'no','building_passage'] else 'layer:'+str(p.get('layer'))]+=1;continue
  w=width(p);surface=line.buffer(w/2,cap_style=1,join_style=1,quad_segs=3)
  if not surface.intersects(scope):continue
  ground.append((f,line,w));surfaces.append(surface)
 rt=STRtree(surfaces);wt=STRtree([g for f,g in waters]);records=[];wet=[];priority=[];represented=0;height_tags=Counter();surface_classes=Counter()
 for index,(f,g) in enumerate(buildings):
  clipped=g.intersection(scope)
  if clipped.area<1e-8:continue
  represented+=1;p=f['properties'];matches=[];point=clipped.representative_point();location=list(inverse(point.x,point.y));height_tags['height' if p.get('height') else 'levels' if p.get('building:levels') else 'no height metadata']+=1
  for j in rt.query(clipped,predicate='intersects'):
   j=int(j);overlap=clipped.intersection(surfaces[j]).area
   if overlap<=1:continue
   rf,line,w=ground[j];rp=rf['properties'];length=clipped.intersection(line).length;category=classify_pair(rp,p,length)
   matches.append({'road_id':rf['id'],'road_name':rp.get('name'),'road_class':rp.get('highway'),'width_m':w,'width_source':width_provenance(rp),'raw_width':rp.get('width'),'raw_lanes':rp.get('lanes'),'overlap_m2':overlap,'clipped_footprint_ratio':overlap/clipped.area,'whole_footprint_ratio':overlap/g.area,'centreline_m':length,'classification':category,'road_tags':{k:rp[k] for k in ['access','motor_vehicle','vehicle','surface','oneway','bridge','tunnel','covered','layer'] if k in rp}});surface_classes[category]+=1
  if matches:
   matches.sort(key=lambda x:(-x['centreline_m'],-x['overlap_m2'],x['road_id']));row={'building_id':f['id'],'name':p.get('name'),'type':p.get('building'),'source_tags':p,'location_lonlat':location,'whole_footprint_area_m2':g.area,'clipped_footprint_area_m2':clipped.area,'clipped_by_audit_scope':g.difference(scope).area>1e-8,'matches':matches};records.append(row)
   unresolved=[m for m in matches if not m['classification'].startswith('mapped ')];review=any(m['centreline_m']>2 or m['clipped_footprint_ratio']>.5 for m in unresolved)
   row['priority_review']=review
   if review:priority.append({'type':'Feature','id':f['id'],'properties':{'building_id':f['id'],'road_ids':sorted({m['road_id'] for m in unresolved}),'location_lonlat':location,'max_road_overlap_ratio':max(m['clipped_footprint_ratio'] for m in unresolved),'max_centreline_m':max(m['centreline_m'] for m in unresolved),'clipped_by_audit_scope':row['clipped_by_audit_scope']},'geometry':mapping(transform(inverse,clipped))})
  for j in wt.query(clipped,predicate='intersects'):
   water,wg=waters[int(j)];area=clipped.intersection(wg).area
   if area>1:wet.append({'building_id':f['id'],'building_type':p.get('building'),'water_id':water['id'],'water_tags':water['properties'],'overlap_m2':area,'clipped_footprint_ratio':area/clipped.area,'location_lonlat':location,'classification':'mapped water/footprint overlap; source review required'})
  if index and index%2000==0:print('Southern footprints audited',index,flush=True)
 records.sort(key=lambda x:(not x['priority_review'],-max(m['centreline_m'] for m in x['matches']),x['building_id']));priority.sort(key=lambda f:(-f['properties']['max_centreline_m'],f['id']))
 report={'status':'source-overlap classification only; accepted geometry unchanged','created_utc':__import__('datetime').datetime.now(__import__('datetime').timezone.utc).isoformat(),'source_snapshot':catalogue['snapshot'],'source_sha256':sources,'runtime_manifest_sha256':baseline,'scope_crs':'EPSG:32644','scope_area_km2':scope.area/1e6,'scope_method':'Installed projected coverage minus the original separately projected core. Whole source identities retained; unique source footprints clipped once, not counted per sector.','source_footprints_in_scope':represented,'height_metadata':dict(height_tags),'nearby_source_road_ways':len(roads),'at_grade_buffered_ways':len(ground),'excluded_road_vertical_tags':dict(excluded),'unique_buildings_with_road_overlaps':len(records),'road_building_pairs':sum(len(r['matches']) for r in records),'pair_classifications':dict(surface_classes),'width_provenance_pairs':dict(Counter(m['width_source'] for r in records for m in r['matches'])),'priority_review_buildings':len(priority),'priority_rule':'Unresolved centreline overlap >2m or clipped-footprint overlap >50%, among source-at-grade pairs with >1m² overlap. Explicit passages/roof/elevated-building tags remain separate clearance-review evidence, not certified conflict-free geometry.','water_building_pairs':len(wet),'unique_water_overlap_buildings':len({r['building_id'] for r in wet}),'processing_seconds':time.monotonic()-start,'limitations':['Source-buffer overlap is not proof of physical misplacement. Width/height inference, source alignment and mapping coverage require independent review.','Roads with bridge/tunnel/nonzero-layer tags are excluded from at-grade triage, except mapped building passages retained as their own category. Actual inferred approach elevation is not used to certify clearance.','Water polygons are mapped inland/source polygons; derived sea and coastline are separately validated.','No source coordinates, topology, width tags or runtime payloads were changed.']}
 for name,value in [('summary',report),('building-road-conflicts',records),('building-water-conflicts',wet)]: (O/f'{name}.json').write_text(json.dumps(value,indent=2))
 (O/'priority-footprints.geojson').write_text(json.dumps({'type':'FeatureCollection','features':priority},separators=(',',':')));(O/'scope-projected.geojson').write_text(json.dumps({'type':'Feature','properties':{'crs':'EPSG:32644'},'geometry':mapping(scope)}));assert sha(manifest)==baseline
 print(json.dumps(report,indent=2))
if __name__=='__main__':main()
