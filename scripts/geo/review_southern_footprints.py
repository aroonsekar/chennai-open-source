"""Matched close-up reference library and source/runtime geometry checks.
Physical interpretation remains open: source agreement is not ground truth.
"""
import json,hashlib,math
from collections import defaultdict
from pathlib import Path
from datetime import datetime,timezone
from shapely.geometry import shape,box,Polygon,LineString
from shapely.ops import transform,unary_union
from shapely.strtree import STRtree
from PIL import Image,ImageDraw
from pyproj import Transformer
from pipeline_scope import ROOT,PROJECT,settings
from footprint_conflicts import width
read=lambda p:json.loads(p.read_text())
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
def parts(g,kind):
 if g.geom_type==kind:return [g]
 return [p for child in getattr(g,'geoms',[]) for p in parts(child,kind)]
def main():
 c=settings();assert not c['candidate'];V=ROOT/'data/chennai/validation/southern-conflicts';REF=ROOT/'data/chennai/references/southern-conflicts';O=ROOT/'public/world/footprint-conflicts/south-01';O.mkdir(parents=True,exist_ok=True)
 catalogue=read(c['source']/'runtime-catalogue.json');acquisitions=[{'record':p,'acquired':read(ROOT/p).get('acquired_utc',read(ROOT/p).get('acquired'))} for p in catalogue['components']]
 audit=read(V/'summary.json');assert sha(c['output']/'manifest.json')==audit['runtime_manifest_sha256']
 for layer,digest in audit['source_sha256'].items():assert sha(c['source']/f'{layer}.geojson')==digest
 rows=[{**r,'kind':'road'} for r in read(V/'building-road-conflicts.json') if r['priority_review']]+[{**r,'kind':'water'} for r in read(V/'building-water-conflicts.json')]
 source={};geos={};trees={}
 for layer in ['roads','buildings','water','parks']:
  fs=read(c['source']/f'{layer}.geojson')['features'];source[layer]={f['id']:f for f in fs};geos[layer]=[(f['id'],transform(PROJECT.transform,shape(f['geometry']))) for f in fs];trees[layer]=STRtree([g for _,g in geos[layer]])
 inverse=Transformer.from_crs(32644,4326,always_xy=True).transform;manifest=read(c['output']/'manifest.json');cache={};cases=[]
 def history(w,layer):
  h=read(REF/'history'/f'{w}.json');eligible=[v for v in h['versions'] if v['timestamp']<=audit['source_snapshot']];v=eligible[-1] if eligible else None;p=source[layer][w]['properties'];tags={k:value for k,value in p.items() if k not in ['source','osm_id','nodes','geometry_verified']}
  evidence={'way_id':w,'url':h['url'],'acquired_utc':h['acquired_utc'],'versions':len(h['versions']),'latest_version':h['versions'][-1]['version'],'latest_timestamp':h['versions'][-1]['timestamp'],'as_of_snapshot':v,'tag_match_to_snapshot':v is not None and tags=={k:value for k,value in v.get('tags',{}).items() if k!='source'},'node_ids_match_to_snapshot':p['nodes']==v.get('nodes') if 'nodes' in p and v else None,'coordinate_limit':'Way histories contain node references, not historical node coordinates. No historical shape/movement claim.'}
  assert evidence['tag_match_to_snapshot'],(w,tags,v)
  if evidence['node_ids_match_to_snapshot'] is not None:assert evidence['node_ids_match_to_snapshot'],w
  return evidence
 def poly(rings,origin):
  ox,oy=origin;rs=[[(ox+x,oy-z) for x,z in r] for r in rings];return Polygon(rs[0],rs[1:])
 for row in rows:
  bid=row['building_id'];f=source['buildings'][bid];g=transform(PROJECT.transform,shape(f['geometry']));a,b,x,y=g.bounds;side=max(120,math.ceil((max(x-a,y-b)+80)/20)*20);cx,cy=(a+x)/2,(b+y)/2;bounds=[cx-side/2,cy-side/2,cx+side/2,cy+side/2];window=box(*bounds);folder=O/bid;folder.mkdir(exist_ok=True);ref=REF/bid;ref.mkdir(exist_ok=True)
  selected={layer:[geos[layer][int(j)] for j in trees[layer].query(window,predicate='intersects')] for layer in geos};runtime_b=[];runtime_water=[];runtime_roads=defaultdict(list);sectors=[]
  for s in manifest['sectors']:
   if not box(*s['bounds']).intersects(window):continue
   sid=s['id'];sectors.append(sid)
   if sid not in cache:cache[sid]=read(c['output']/f'{sid}.json')
   d=cache[sid];ox,oy=d['origin']
   runtime_b.extend(poly(v['rings'],d['origin']) for v in d['buildings'] if v['id']==bid)
   if row['kind']=='water':runtime_water.extend(poly(v['rings'],d['origin']) for v in d['surfaces'] if v['kind']=='water' and v['id']==row['water_id'])
   for line in d['lines']:
    if line['kind']=='roads':runtime_roads[line['id']].append(LineString([(ox+x,oy-z) for x,z in line['points']]))
  expected=g.intersection(c['scope']);actual=unary_union(runtime_b);deviation=expected.hausdorff_distance(actual);missing=expected.difference(actual.buffer(.002)).area;extra=actual.difference(expected.buffer(.002)).area;assert deviation<.002 and missing<.001 and extra<.001,(bid,deviation,missing,extra)
  counterpart=[m['road_id'] for m in row['matches']] if row['kind']=='road' else [row['water_id']];history_records=[history(bid,'buildings')]+[history(w,'roads' if row['kind']=='road' else 'water') for w in counterpart];road_checks=[]
  for w in counterpart if row['kind']=='road' else []:
   sg=transform(PROJECT.transform,shape(source['roads'][w]['geometry'])).intersection(window).intersection(c['scope']);rg=unary_union(runtime_roads[w]).intersection(window);dev=sg.hausdorff_distance(rg);lost=sg.difference(rg.buffer(.002)).length;assert dev<.002 and lost<.001,(w,dev,lost);road_checks.append({'id':w,'max_deviation_m':dev,'missing_beyond_2mm_m':lost})
  water_check=None
  if row['kind']=='water':
   wg=transform(PROJECT.transform,shape(source['water'][row['water_id']]['geometry'])).intersection(window).intersection(c['scope']);aw=unary_union(runtime_water).intersection(window);water_check={'boundary_deviation_m':wg.hausdorff_distance(aw),'missing_beyond_2mm_m2':wg.difference(aw.buffer(.002)).area};assert water_check['boundary_deviation_m']<.002 and water_check['missing_beyond_2mm_m2']<.001
  def make_map(diagnostic=False):
   im=Image.new('RGB',(768,768),'#e8e1cb');draw=ImageDraw.Draw(im);xy=lambda p:((p[0]-bounds[0])/side*768,(bounds[3]-p[1])/side*768)
   def paint(geometry,color):
    # Mask preserves holes without erasing geometry already beneath the layer.
    mask=Image.new('L',im.size,0);md=ImageDraw.Draw(mask)
    for p in parts(geometry.intersection(window),'Polygon'):
     md.polygon([xy(p) for p in p.exterior.coords],fill=255)
     for ring in p.interiors:md.polygon([xy(p) for p in ring.coords],fill=0)
    im.paste(color,(0,0),mask)
   for layer,color in [('water','#83b9bd'),('parks','#a7bd83')]:
    for w,p in selected[layer]:paint(p,color)
   for w,line in selected['roads']:paint(line.buffer(width(source['roads'][w]['properties'])/2,quad_segs=3),'#858b85')
   for w,p in selected['buildings']:paint(p,'#c99e83')
   if diagnostic:
    for polygon in parts(g,'Polygon'):
     for ring in [polygon.exterior,*polygon.interiors]:draw.line([xy(p) for p in ring.coords],fill='#c22c49',width=3)
    for w,line in selected['roads']:
     for segment in parts(line.intersection(window),'LineString'):draw.line([xy(p) for p in segment.coords],fill='#243b47',width=2)
    draw.text((12,12),'N (up) | source footprints + road centrelines',fill='#243b47')
   return im
  make_map().save(folder/'reference.png');make_map(True).save(folder/'diagnostic.png')
  p=f['properties'];maxcentre=max((m['centreline_m'] for m in row.get('matches',[])),default=0)
  finding=('Mapped building is wholly within mapped reservoir; structure role and water outline need independent evidence.' if row['kind']=='water' else 'Large mapped apartment outline contains private road centrelines. A compound-outline tagging error is a hypothesis, not a verified correction.' if g.area>10000 and maxcentre>100 else 'Relative building layer tag is not a metre clearance. Preserve footprint; verify ground relationship.' if p.get('layer') else 'Mapped road centreline intersects the footprint. Width reduction alone cannot resolve this source disagreement.' if maxcentre>2 else 'Overlap is driven by a class-inferred road width; source has no measured width. Do not shrink or move either feature without evidence.')
  meta={'id':bid,'source':'Frozen OpenStreetMap runtime catalogue; separate live public way-history evidence','snapshot':audit['source_snapshot'],'source_acquisition_records':acquisitions,'audit_created_utc':audit['created_utc'],'reference_created_utc':datetime.now(timezone.utc).isoformat(),'source_sha256':audit['source_sha256'],'runtime_manifest_sha256':audit['runtime_manifest_sha256'],'bbox':list(transform(inverse,window).bounds),'map_bounds':bounds,'map_crs':'EPSG:32644','source_crs':'EPSG:4326','north_up':True,'pixels':768,'metres_per_pixel':side/768,'sectors':sectors,'attribution':'© OpenStreetMap contributors; ODbL-1.0','scope':'Matched source map, diagnostic overlay and actual flat WebGL validation view. Map raster is supplementary; no physical building/clearance verification.'}
  result={'id':bid,'kind':row['kind'],'finding':finding,'physical_status':'unresolved; accepted geometry retained','source_evidence':row,'geometry':{'max_footprint_deviation_m':deviation,'missing_beyond_2mm_m2':missing,'excess_beyond_2mm_m2':extra,'footprint_iou':expected.intersection(actual).area/expected.union(actual).area,'roads':road_checks,'water':water_check},'histories':history_records,'metadata':meta}
  for dest in [ref,folder]:(dest/'metadata.json').write_text(json.dumps(meta,indent=2))
  (folder/'review.json').write_text(json.dumps(result,indent=2));cases.append(result);print(bid,round(deviation,6),finding,flush=True)
 summary={'case_count':len(cases),'priority_road_cases':sum(r['kind']=='road' for r in cases),'water_cases':sum(r['kind']=='water' for r in cases),'source_way_histories':len({h['way_id'] for r in cases for h in r['histories']}),'geometry_passed':len(cases),'physical_cases_resolved':0,'max_footprint_deviation_m':max(r['geometry']['max_footprint_deviation_m'] for r in cases),'runtime_manifest_sha256':audit['runtime_manifest_sha256'],'cases':cases}
 for path in [V/'priority-review.json',O/'review.json']:path.write_text(json.dumps(summary,indent=2))
 (O/'summary.json').write_text(json.dumps(audit,indent=2));assert sha(c['output']/'manifest.json')==audit['runtime_manifest_sha256'];print({k:v for k,v in summary.items() if k!='cases'})
if __name__=='__main__':main()
