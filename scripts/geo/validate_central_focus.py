"""Independent focused source geometry, graph and retained-payload acceptance."""
import json,hashlib,time
from pathlib import Path
from collections import defaultdict
from shapely.geometry import shape,box,Polygon,LineString,Point
from shapely.ops import transform,unary_union
from pipeline_scope import ROOT,PROJECT
from geometry_metrics import missing_area, window_containment
from road_graph import RoadGraph,add_way
read=lambda p:json.loads(p.read_text())
O=ROOT/'data/chennai/focus/central-neighbourhoods';M=ROOT/'data/chennai/master';W=ROOT/'public/world';V=ROOT/'data/chennai/validation';focus=read(O/'focus.json');scope=shape(read(O/'boundary-projected.geojson')['geometry']);manifest=read(W/'manifest.json');start=time.monotonic()
generated={k:defaultdict(list) for k in ['roads','coastline','waterways','railways','buildings','building-parts','water','parks']};untrimmed={k:defaultdict(list) for k in generated};cells=[]
for sid in focus['sectors']:
 data=read(W/(sid+'.json'));ox,oy=data['origin'];pol=lambda rings:Polygon([(ox+x,oy-z) for x,z in rings[0]], [[(ox+x,oy-z) for x,z in ring] for ring in rings[1:]])
 for line in data['lines']:
  if line['kind'] in generated:
   raw=LineString([(ox+x,oy-z) for x,z in line['points']]);g=raw.intersection(scope)
   if g.length>.001:untrimmed[line['kind']][line['id']].append(raw)
   if g.length>.001:generated[line['kind']][line['id']].append(g)
 for key,source in [('buildings','buildings'),('buildingParts','building-parts'),('surfaces',None)]:
  for item in data.get(key,[]):
   layer=source or item['kind']
   if layer not in ['buildings','building-parts','water','parks'] or item.get('id','').startswith('sea-'):continue
   raw=pol(item['rings']);g=raw.intersection(scope)
   if g.area>1e-9:untrimmed[layer][item['id']].append(raw)
   if g.area>1e-9:generated[layer][item['id']].append(g)
 metric=read(V/sid/'metrics.json');assert metric['status'].startswith('source-fidelity'),(sid,metric['status'])
 cells.append({'id':sid,'payload_sha256':hashlib.sha256((W/(sid+'.json')).read_bytes()).hexdigest(),'existing_raster_status':metric['status'],'source_map_sha256':hashlib.sha256((V/sid/'reference.png').read_bytes()).hexdigest()})
results={};full=RoadGraph();clipped=RoadGraph()
for layer in generated:
 source=read(M/(layer+'.geojson'))['features'];expected=set();missing=[];fail=[];maxdev=0;missing_measure=0;source_measure=0;outside_measure=0;degenerate=[]
 for f in source:
  projected=transform(PROJECT.transform,shape(f['geometry']));g=projected.intersection(scope);linear=layer in ['roads','coastline','waterways','railways'];measure=g.length if linear else g.area
  if measure<(.001 if linear else 1e-9):continue
  sid=f['id'];expected.add(sid);source_measure+=measure
  if layer=='roads':add_way(full,clipped,sid,f['properties']['nodes'],list(projected.coords),scope)
  if sid not in generated[layer]:missing.append({'id':sid,'source_measure':measure});continue
  actual=unary_union(generated[layer][sid]);dev=g.hausdorff_distance(actual);maxdev=max(maxdev,dev)
  missing_value=g.difference(actual.buffer(.002)).length if linear else missing_area(g,actual);outside=actual.difference(g.buffer(.002)).length if linear else missing_area(actual,g);missing_measure+=missing_value;outside_measure+=outside
  if dev>.002 or missing_value>.001 or outside>.001:
   proof=window_containment(projected,unary_union(untrimmed[layer][sid]),scope,linear)
   fail.append({'id':sid,'raw_hausdorff_m':dev,'missing_beyond_2mm':missing_value,'outside_beyond_2mm':outside,'untrimmed_source_proof':proof,'classification':'inspection-window clipping amplification' if max(proof.values())<1e-8 else 'unresolved source mismatch'})
 results[layer]={'source_features':len(expected),'represented_features':len(expected&set(generated[layer])),'missing':missing,'unexpected_ids':sorted(set(generated[layer])-expected),'source_length_m' if linear else 'source_area_m2':source_measure,'missing_beyond_2mm':missing_measure,'outside_beyond_2mm':outside_measure,'max_raw_hausdorff_m':maxdev,'flags':fail}
 print(layer,json.dumps({k:v for k,v in results[layer].items() if k not in ['flags','missing']}), 'flags',len(fail),'missing',missing[:3],flush=True)
components=clipped.components();largest=set(components[0]['nodes']);anchors=[]
for area in focus['areas']:
 xy=area['xy'];node=min(clipped.coordinates,key=lambda n:__import__('math').dist(xy,clipped.coordinates[n]));distance=__import__('math').dist(xy,clipped.coordinates[node]);anchors.append({'name':area['name'],'nearest_node':node,'anchor_to_node_m':distance,'in_largest_shared_node_component':node in largest})
report={'status':'needs investigation' if any(v['missing'] or v['unexpected_ids'] or any(f['classification']!='inspection-window clipping amplification' for f in v['flags']) for v in results.values()) or not all(r['in_largest_shared_node_component'] for r in anchors) else 'focused geographic source checks passed','area_km2':scope.area/1e6,'layers':results,'road_graph':{'nodes':len(clipped.parent),'edges':len(clipped.edges),'components':len(components),'largest_nodes':len(largest),'area_anchor_connectivity':anchors,'limits':'Undirected source node connectivity. Private access, one-way and turn restrictions are not traffic/navigation certification. Nearest node distance is reported; no road/connector invented.'},'cells':cells,'tolerance_m':.002,'source_snapshot':'2026-11-14T21:20:41Z','source_roads_sha256':hashlib.sha256((M/'roads.geojson').read_bytes()).hexdigest(),'runtime_manifest_sha256':hashlib.sha256((W/'manifest.json').read_bytes()).hexdigest(),'seconds':time.monotonic()-start,'limits':'Preservation of available OSM geometry, not survey accuracy, physical completeness, measured heights or full architecture. Raw clipped Hausdorff flags remain explicit. Inspection-window edge amplification is accepted only if independent bidirectional containment against untrimmed source/generated geometry has zero missing/excess beyond the unchanged 2 mm tolerance. No source or generated geometry is changed.'}
(O/'geometry.json').write_text(json.dumps(report,indent=2));print(report['status'],report['seconds'])

assert report['status']=='focused geographic source checks passed', 'Focused geographic evidence needs investigation'
