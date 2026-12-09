"""Independent directed source-side probes against actual serialized sea polygons.
Also compare the corrected sea derivation with unchanged retained-cell surfaces.
"""
import json,sys,math
from pathlib import Path
from shapely.geometry import shape,Point,Polygon,LineString,box
from shapely.ops import transform,unary_union
from shapely import STRtree
from pipeline_scope import settings,ROOT,PROJECT
from coastline import sea_from_coastline
from geometry_metrics import missing_area
c=settings();manifest=json.load(open(c['output']/'manifest.json'));selected={s['id'] for s in manifest['sectors']};old=json.load(open(ROOT/'public/world/manifest.json'));rows=[];actual={};coast=[transform(PROJECT.transform,shape(f['geometry'])) for f in json.load(open(c['source']/'coastline.geojson'))['features']];all_coast=unary_union(coast)
def sea(data):
 ox,oy=data['origin'];out=[]
 for item in data['surfaces']:
  if item['kind']!='water' or not item['id'].startswith('sea-'):continue
  rings=[[(ox+x,oy-z) for x,z in ring] for ring in item['rings']];out.append(Polygon(rings[0],rings[1:]))
 return unary_union(out)
for s in manifest['sectors']:actual[s['id']]=sea(json.load(open(c['output']/(s['id']+'.json'))))
scope=c['scope'].intersection(unary_union([box(*s['bounds']) for s in manifest['sectors']])).buffer(-.2)
checked={'sea':0,'land':0};failed=[]
for line in coast:
 for a,b in zip(line.coords,list(line.coords)[1:]):
  dx,dy=b[0]-a[0],b[1]-a[1];length=math.hypot(dx,dy)
  if length<2:continue
  segment=LineString([a,b]);mid=segment.interpolate(.5,normalized=True)
  for sign,side in [(1,'sea'),(-1,'land')]:
   point=Point(mid.x+sign*dy/length*5,mid.y-sign*dx/length*5)
   if not scope.covers(point) or all_coast.distance(point)<4.999:continue
   sid=f'utm44-{math.floor(point.x/2000)}-{math.floor(point.y/2000)}'
   if sid not in actual:continue
   checked[side]+=1;wet=actual[sid].buffer(.002).covers(point)
   if wet!=(side=='sea'):failed.append({'sector':sid,'xy':[point.x,point.y],'expected':side,'actual_sea':wet})
expected=unary_union(sea_from_coastline(coast,c['scope']));retained=[]
for s in old['sectors']:
 if s['id'] in selected:continue
 data=json.load(open(ROOT/'public/world'/(s['id']+'.json')));e=expected.intersection(box(*s['bounds']));a=sea(data)
 missing=missing_area(e,a);outside=missing_area(a,e)
 retained.append({'id':s['id'],'missing_beyond_2mm_m2':missing,'outside_beyond_2mm_m2':outside})
fail_retained=[r for r in retained if max(r['missing_beyond_2mm_m2'],r['outside_beyond_2mm_m2'])>1e-6]
report={'status':'pass' if not failed and not fail_retained and min(checked.values())>0 else 'failed','method':'Independent 5 m right/left offsets from original directed OSM coastline segments versus serialized sea surfaces. Samples near other shore segments or coverage edge excluded. OSM convention: land left, sea right. Retained-cell polygons additionally compared to envelope-derived sea at 2 mm tolerance. No physical/survey accuracy claim.','checked':checked,'failed_side_probes':failed,'retained_cells':len(retained),'failed_retained_cells':fail_retained,'retained_checks':retained,'expected_sea_area_km2':expected.area/1e6}
(c['validation']/'coastline-side-validation.json').write_text(json.dumps(report,indent=2));print(json.dumps({k:v for k,v in report.items() if k!='retained_checks'},indent=2));assert report['status']=='pass'
