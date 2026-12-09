"""Classify source conflicts without modifying mapped geometry or inventing junctions."""
import json, math, time
from pathlib import Path
if (Path(__file__).resolve().parents[2]/'data/chennai/master/runtime-catalogue.json').exists():
 raise RuntimeError('Historical core conflict audit: expanded sources are installed. Preserve its baseline; use audit_runtime_graph.py for current topology and an isolated scope for new footprint conflicts.')
from collections import Counter, defaultdict
from shapely.geometry import shape, box, mapping
from shapely.ops import transform
from shapely import make_valid
from shapely.strtree import STRtree
from pyproj import Transformer
from parameters import length, number
ROOT=Path(__file__).resolve().parents[2]; M=ROOT/'data/chennai/master'; V=ROOT/'data/chennai/validation'; start=time.time()
P=Transformer.from_crs(4326,32644,always_xy=True); I=Transformer.from_crs(32644,4326,always_xy=True)
core=transform(P.transform,box(80.18,12.9,80.32,13.12))
def load(name):
 out=[]
 for f in json.loads((M/(name+'.geojson')).read_text())['features']:
  g=transform(P.transform,shape(f['geometry']))
  if not g.is_valid:g=make_valid(g)
  out.append((g,f['properties']))
 return out
roads=load('roads'); buildings=load('buildings'); waters=load('water')
parent={}; node_xy={}; comp_ways=defaultdict(list)
def find(a):
 parent.setdefault(a,a)
 while parent[a]!=a:parent[a]=parent[parent[a]];a=parent[a]
 return a
for g,p in roads:
 nodes=p.get('nodes',[])
 for n,c in zip(nodes,g.coords):node_xy[n]=c
 for a,b in zip(nodes,nodes[1:]):parent[find(a)]=find(b)
for j,(g,p) in enumerate(roads):
 nodes=p.get('nodes',[])
 if nodes:comp_ways[find(nodes[0])].append(j)
components=sorted(comp_ways.values(),key=lambda ids:len(set(n for j in ids for n in roads[j][1]['nodes'])),reverse=True)
main=[roads[j][0] for j in components[0]]; main_tree=STRtree(main); component_reports=[]; component_features=[]
for ci,ids in enumerate(components):
 gs=[roads[j][0] for j in ids]; tags=[roads[j][1] for j in ids]; nodes=set(n for p in tags for n in p['nodes']); near_boundary=any(g.distance(core.boundary)<25 for g in gs); restricted=all(p.get('access') in ('private','no','destination','customers') for p in tags); service=all(p.get('highway') in ('service','living_street') for p in tags)
 nearest=min((g.distance(main[int(main_tree.nearest(g))]) for g in gs),default=None) if ci else None
 category='main connected network' if ci==0 else 'restricted access tags' if restricted else 'extract boundary vicinity' if near_boundary else 'service-only island' if service else 'unresolved disconnected public network'
 report={'component':ci,'classification':category,'nodes':len(nodes),'way_count':len(ids),'length_m':sum(g.length for g in gs),'nearest_main_network_m':nearest,'way_ids':[p['osm_id'] for p in tags],'road_classes':dict(Counter(p.get('highway') for p in tags)),'access_tags':dict(Counter(p.get('access','unspecified') for p in tags)),'note':'Classification is evidence for review, not proof that a junction is missing.'}
 component_reports.append(report)
 if ci:
  for g,p in zip(gs,tags):component_features.append({'type':'Feature','geometry':mapping(transform(I.transform,g)),'properties':{'component':ci,'classification':category,'osm_id':p['osm_id'],'name':p.get('name'),'nearest_main_network_m':nearest}})
print('graph classified',len(components),flush=True)
widths={'motorway':16,'trunk':14,'primary':12,'secondary':10,'tertiary':8,'residential':6,'unclassified':6,'service':4,'living_street':5}
def width(p):
 if p.get('width'):return max(2,min(40,length(p['width'],6))),'tag'
 if p.get('lanes'):return max(3,min(40,number(p['lanes'],2)*3.2)),'lanes-inferred'
 return widths.get(p.get('highway','').replace('_link',''),6),'class-inferred'
surfaces=[]; ground=[]
for g,p in roads:
 if (p.get('bridge') and p['bridge']!='no') or (p.get('tunnel') and p['tunnel']!='no') or number(p.get('layer'),0)!=0:continue
 w,why=width(p);surfaces.append(g.buffer(w/2,cap_style=1,join_style=1,quad_segs=3));ground.append((g,p,w,why))
rt=STRtree(surfaces);wt=STRtree([g for g,p in waters]);records=[];water_records=[];candidates=[]
for bi,(g,p) in enumerate(buildings):
 c=g.intersection(core)
 if c.is_empty:continue
 matches=[]
 for j in rt.query(c,predicate='intersects'):
  j=int(j); overlap=c.intersection(surfaces[j]).area
  if overlap<=1:continue
  line,t,w,why=ground[j]; centerline_m=c.intersection(line).length
  category='mapped building passage' if t.get('covered')=='yes' or t.get('tunnel')=='building_passage' else 'centreline intersects footprint' if centerline_m>.1 else 'tagged-width edge conflict' if why=='tag' else 'inferred-width edge conflict'
  matches.append({'road_id':t['osm_id'],'road_name':t.get('name'),'road_class':t.get('highway'),'width_m':w,'width_source':why,'overlap_m2':overlap,'footprint_ratio':overlap/c.area,'centreline_m':centerline_m,'classification':category})
 if matches:
  row={'building_id':p['osm_id'],'name':p.get('name'),'type':p.get('building'),'centroid_lonlat':list(I.transform(c.centroid.x,c.centroid.y)),'matches':matches};records.append(row)
  if any(m['centreline_m']>2 or m['footprint_ratio']>.5 for m in matches):candidates.append({'type':'Feature','geometry':mapping(transform(I.transform,c)),'properties':{'building_id':p['osm_id'],'road_ids':','.join(m['road_id'] for m in matches),'max_overlap_ratio':max(m['footprint_ratio'] for m in matches),'centreline_m':sum(m['centreline_m'] for m in matches)}})
 for j in wt.query(c,predicate='intersects'):
  water,t=waters[int(j)];area=c.intersection(water).area
  if area>1:water_records.append({'building_id':p['osm_id'],'building_type':p.get('building'),'water_id':t['osm_id'],'water_name':t.get('name'),'overlap_m2':area,'footprint_ratio':area/c.area,'centroid_lonlat':list(I.transform(c.centroid.x,c.centroid.y)),'classification':'mapped water/footprint overlap; requires source review'})
 if bi%50000==0:print('buildings audited',bi,flush=True)
counts=Counter(m['classification'] for r in records for m in r['matches']); report={'method':'Unique source footprints clipped to core; at-grade road buffers only, excluding bridge/tunnel/nonzero-layer ways. Overlap >1m² per pair. Categories describe evidence; none authorizes moving source geometry. Different from raw per-sector flags, which include duplicate boundary parts and bridge ways with missing layer tags. Sea excluded here: coastline already checked independently.','road_component_classifications':dict(Counter(c['classification'] for c in component_reports)),'component_count':len(component_reports),'unique_buildings_with_at_grade_road_conflicts':len(records),'road_building_pair_classifications':dict(counts),'priority_review_buildings':len(candidates),'water_building_pairs':len(water_records),'unique_water_conflict_buildings':len(set(r['building_id'] for r in water_records)),'processing_seconds':time.time()-start}
for name,content in [('road-components',component_reports),('building-road-conflicts',records),('building-water-conflicts',water_records),('conflict-summary',report)]: (V/(name+'.json')).write_text(json.dumps(content,indent=2))
for name,features in [('road-islands',component_features),('priority-building-conflicts',candidates)]: (V/(name+'.geojson')).write_text(json.dumps({'type':'FeatureCollection','features':features},separators=(',',':')))
(V/'CONFLICT_REVIEW.md').write_text('# Source conflict triage\n\nNo source feature was moved or deleted. This audit narrows review priorities; it does not certify that disconnected roads should be connected.\n\n```json\n'+json.dumps(report,indent=2)+'\n```\n\n`road-islands.geojson` identifies every minor component. `priority-building-conflicts.geojson` identifies centreline crossings or >50% road overlap. Pair-level data retain source IDs, dimensions and evidence. Inspect source histories and lawful aerial/ground references before correcting geography.\n')
print(json.dumps(report,indent=2),flush=True)
