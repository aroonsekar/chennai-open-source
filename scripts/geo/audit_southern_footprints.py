"""Compare pinned OSM and Overture lineage in matched bounds; no runtime edits."""
import json,hashlib,time,math,html
from pathlib import Path
from collections import Counter
from datetime import datetime,timezone
from shapely.geometry import shape,box,Polygon,mapping
from shapely.ops import transform,unary_union
from shapely.strtree import STRtree
from pyproj import Transformer
from PIL import Image,ImageDraw
from footprint_screening import provenance,reasons
from ribbon_profiles import width
R=Path(__file__).resolve().parents[2];D=R/'data/chennai/references/south-01-buildings';OUT=D/'audit';PUB=R/'public/world/footprint-audit/south-01';M=R/'data/chennai/master';P=Transformer.from_crs(4326,32644,always_xy=True).transform
OUT.mkdir(exist_ok=True);PUB.mkdir(parents=True,exist_ok=True)
def read(p):return json.loads(p.read_text())
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def polygons(g):
 if g.geom_type=='Polygon':yield g
 elif hasattr(g,'geoms'):
  for p in g.geoms:yield from polygons(p)
def layer(name,region):
 result=[]
 for f in read(M/(name+'.geojson'))['features']:
  g=shape(f['geometry'])
  if g.intersects(region):result.append((f,transform(P,g)))
 return result

def main():
 start=time.monotonic();acq=read(D/'acquisition.json');assert sha(D/'overture.geojson')==acq['sha256'];region_ll=box(*acq['bbox']);region=transform(P,region_ll)
 manifest_hash=sha(R/'public/world/manifest.json');buildings_hash=sha(M/'buildings.geojson')
 sources={name:layer(name,region_ll) for name in ['buildings','roads','water','parks']}
 blockers={name:[g if name!='roads' else g.buffer(width(f['properties'])/2,cap_style=1,join_style=1,quad_segs=3) for f,g in fs if g.is_valid] for name,fs in sources.items()}
 # Add mapped sea from the accepted world, including coast-closure geometry.
 sea=[];cells=read(R/'data/chennai/expansion/south-01/profiles/world/manifest.json')['sectors']
 for cell in cells:
  data=read(R/'public/world'/(cell['id']+'.json'));ox,oy=data['origin']
  for surf in data['surfaces']:
   if surf['kind']!='water':continue
   rings=surf['rings'];g=Polygon([(ox+x,oy-z) for x,z in rings[0]], [[(ox+x,oy-z) for x,z in ring] for ring in rings[1:]])
   if g.is_valid:sea.append(g)
 blockers['water']+=sea
 trees={name:STRtree(gs) for name,gs in blockers.items()}
 features=read(D/'overture.geojson')['features'];assert len({f['id'] for f in features})==len(features);rows=[];geoms=[];kind_counts=Counter();lineage=Counter();invalid=[]
 for f in features:
  g=transform(P,shape(f['geometry']));kind,confidence=provenance(f['properties']);kind_counts[kind]+=1
  lineage.update(s.get('dataset','unknown') for s in f['properties'].get('sources',[]) if s.get('property') in ['',None,'geometry'])
  overlap={};intersected={}
  if g.is_valid and not g.is_empty:
   for name,tree in trees.items():
    hits=[int(i) for i in tree.query(g,predicate='intersects')];intersection=[g.intersection(blockers[name][i]) for i in hits]
    overlap[name]=unary_union(intersection).area if intersection else 0
    intersected[name]=len(hits)
  else:invalid.append(f['id'])
  rows.append({'id':f['id'],'provenance':kind,'confidence':confidence,'area_m2':g.area,'valid':g.is_valid and not g.is_empty,'overlap_area_m2':overlap,'overlapping_source_feature_counts':intersected,'centroid_utm':[g.centroid.x,g.centroid.y] if not g.is_empty else None})
  geoms.append(g)
 print('Classified reference footprints',len(rows),flush=True)
 ml=[i for i,r in enumerate(rows) if r['provenance']=='machine-detected' and r['valid']];tree=STRtree([geoms[i] for i in ml]);duplicates=set();pairs=[]
 for j,index in enumerate(ml):
  for other in tree.query(geoms[index],predicate='intersects'):
   if int(other)<=j:continue
   second=ml[int(other)];area=geoms[index].intersection(geoms[second]).area
   if area>.5:duplicates.update([index,second]);pairs.append({'a':rows[index]['id'],'b':rows[second]['id'],'overlap_m2':area})
 counts=Counter();eligible=[]
 for i,row in enumerate(rows):
  row['screening_reasons']=reasons(row['provenance'],row['confidence'],row['valid'],row['area_m2'],row['overlap_area_m2'],i in duplicates)
  row['status']='screened inference candidate; not independently verified' if not row['screening_reasons'] else 'excluded from candidate supplement; retained for review'
  counts.update(row['screening_reasons'])
  if not row['screening_reasons']:eligible.append(i)
 candidates=[{**features[i],'properties':{**features[i]['properties'],'polam_provenance':'machine-detected; not independently verified','polam_screening':rows[i]}} for i in eligible]
 (OUT/'screened-candidates.geojson').write_text(json.dumps({'type':'FeatureCollection','features':candidates},separators=(',',':')))
 (OUT/'feature-review.json').write_text(json.dumps({'features':rows,'ml_overlap_pairs':pairs},separators=(',',':')))
 # Matched north-up references: geometry/source provenance, not reconstruction validation.
 geom_tree=STRtree(geoms);osm_geoms=blockers['buildings'];osm_tree=trees['buildings'];bounds_rows=[]
 colors={'osm':'#c99e83','machine-detected':'#689db2','excluded':'#d8af82','ground':'#eee7d6','water':'#bad9d9','road':'#8b938b','park':'#c0d1a4'}
 def draw_geometry(draw,g,bounds,color,outline=None):
  x0,y0,x1,y1=bounds;xy=lambda p:((p[0]-x0)/(x1-x0)*768,(y1-p[1])/(y1-y0)*768)
  for poly in polygons(g):
   draw.polygon([xy(p) for p in poly.exterior.coords],fill=color,outline=outline)
   for ring in poly.interiors:draw.polygon([xy(p) for p in ring.coords],fill=colors['ground'])
 for cell in cells:
  bounds=cell['bounds'];area=box(*bounds).intersection(region);ids=[int(i) for i in geom_tree.query(area,predicate='intersects')];osm=[int(i) for i in osm_tree.query(area,predicate='intersects')];folder=PUB/cell['id'];folder.mkdir(exist_ok=True)
  for mode in ['osm','lineage']:
   im=Image.new('RGB',(768,768),colors['ground']);draw=ImageDraw.Draw(im)
   for name,color in [('parks','park'),('water','water'),('roads','road')]:
    for i in trees[name].query(area,predicate='intersects'):draw_geometry(draw,blockers[name][int(i)].intersection(area),bounds,colors[color])
   for i in osm:draw_geometry(draw,osm_geoms[i].intersection(area),bounds,colors['osm'])
   if mode=='lineage':
    for i in ids:
     if rows[i]['provenance']=='osm-reuse' or not rows[i]['valid']:continue
     draw_geometry(draw,geoms[i].intersection(area),bounds,colors['machine-detected'] if not rows[i]['screening_reasons'] else colors['excluded'])
   im.save(folder/(mode+'.png'))
  metadata={'sector':cell['id'],'bounds':bounds,'crs':'EPSG:32644','north_up':True,'pixels':768,'metres_per_pixel':2000/768,'source_snapshot':read(M/'runtime-catalogue.json')['snapshot'],'reference_release':acq['release'],'acquired':acq['acquired'],'attribution':acq['attribution'],'license':acq['license'],'osm_footprints_intersecting':len(osm),'overture_features_intersecting':len(ids),'screened_candidates_intersecting':sum(not rows[i]['screening_reasons'] for i in ids),'role':'Matched reference provenance audit, not an actual-world render or physical accuracy score.'}
  (folder/'reference.json').write_text(json.dumps(metadata,indent=2));bounds_rows.append(metadata)
 stats={'date':datetime.now(timezone.utc).isoformat(),'scope':'south-01 acquisition band; reference only','bbox':acq['bbox'],'reference_features':len(rows),'source_osm_footprints':len(sources['buildings']),'provenance_counts':dict(kind_counts),'source_lineage_counts':dict(lineage),'screening_reason_counts':dict(counts),'ml_only_screening_reason_counts':dict(Counter(reason for row in rows if row['provenance']=='machine-detected' for reason in row['screening_reasons'])),'screened_candidates_sha256':sha(OUT/'screened-candidates.geojson'),'screened_candidates':len(candidates),'invalid_geometry_ids':invalid,'overlapping_ml_pairs':len(pairs),'screened_area_m2':sum(geoms[i].area for i in eligible),'sector_references':len(cells),'processing_seconds':time.monotonic()-start,'runtime_manifest_sha256_unchanged':manifest_hash,'osm_buildings_sha256_unchanged':buildings_hash,'reference_sha256':acq['sha256'],'thresholds':{'minimum_confidence':.85,'min_area_m2':10,'max_area_m2':100000,'overlap_flag_m2':.5},'limitations':['Machine-learning confidence is not surveyed correctness or complete recall.','Unmapped roads/water/parks can still conflict; exclusion depends on available OSM and inferred road widths.','Overture OSM lineage is older/reused, not independent evidence.','This reference audit does not modify runtime or master OSM; the optional inferred pilot is a separate pipeline.','A screened footprint still requires visual/source review before a separately labelled inferred rendering pilot.'],'sector_counts':bounds_rows}
 assert sha(R/'public/world/manifest.json')==manifest_hash and sha(M/'buildings.geojson')==buildings_hash
 (OUT/'metrics.json').write_text(json.dumps(stats,indent=2));(PUB/'metrics.json').write_text(json.dumps(stats,indent=2))
 title='Southern footprints · source and inference audit'
 content=''.join(f'<article><h2>{r["sector"]}</h2><p>OSM: {r["osm_footprints_intersecting"]}; Overture: {r["overture_features_intersecting"]}; screened inference candidates: {r["screened_candidates_intersecting"]}</p><div>'+''.join(f'<figure><a href="{r["sector"]}/{mode}.png"><img loading="lazy" src="{r["sector"]}/{mode}.png"></a><figcaption>{label}</figcaption></figure>' for mode,label in [('osm','Pinned OSM reference'),('lineage','OSM + external source audit')])+f'</div><a href="{r["sector"]}/reference.json">Bounds, provenance and scale</a></article>' for r in bounds_rows)
 (PUB/'index.html').write_text(f'<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width"><link rel="icon" href="data:,"><title>{title}</title><style>body{{font:15px system-ui;background:#eee7d6;color:#294d44;margin:24px auto;max-width:1200px;padding:0 16px}}article{{background:#fff8e8;padding:16px;margin:20px 0;border-radius:16px}}article div{{display:flex;flex-wrap:wrap}}figure{{margin:4px;width:48%}}img{{width:100%}}a{{color:#286b66}}@media(max-width:600px){{figure{{width:100%}}}}</style><h1>{title}</h1><p>Reference-only audit. {len(rows):,} Overture records; {len(candidates):,} pass conservative screening as <strong>unverified machine-detected candidates</strong>. None has been merged into accepted OSM. A <a href="/world/inferred/south-01/">separately labelled opt-in pilot</a> is available.</p><p>Terracotta: accepted OSM footprints. Blue: screened inferred candidates. Sand: external detections excluded for overlap, confidence or geometry review. Reused OSM in Overture is not independent verification. All pairs share identical north-up 2 km UTM44 bounds and 768 px scale.</p><p>© OpenStreetMap contributors; Overture Maps Foundation; Microsoft Global ML Building Footprints; Google Open Buildings. ODbL / Google source CC BY 4.0. <a href="https://docs.overturemaps.org/attribution/">Attribution</a> · <a href="metrics.json">Measured screening</a> · <a href="/world.html">Explorer</a></p>'+content)
 (OUT/'report.md').write_text(f'# Southern building provenance audit\n\nReference-only: {len(rows):,} Overture records, {kind_counts["osm-reuse"]:,} reused OSM, {kind_counts["machine-detected"]:,} machine-detected. {len(candidates):,} inferred candidates pass conservative source-overlap/geometry/confidence screening. No geographic or architectural completeness claim. No changes to accepted master or runtime payloads.\n\nLineage: {dict(lineage)}. Exclusion reasons (overlapping categories): {dict(counts)}. ML overlap pairs: {len(pairs)}. Invalid geometries: {len(invalid)}.\n\nMatched source-reference gallery: `/world/footprint-audit/south-01/` (45 cells, 2 km north-up bounds, 768²). This is not a 3D validation gallery. Next: inspect representative candidates against lawful imagery or independent references, then stage a separately labelled inferred layer; never silently replace source footprints or report inferred detections as verified buildings.\n')
 print(json.dumps({k:v for k,v in stats.items() if k not in ['sector_counts','invalid_geometry_ids']},indent=2))
if __name__=='__main__':main()
