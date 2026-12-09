"""Measured directed road paths; retain explicit route-identification uncertainty."""
import json,heapq,math
from pathlib import Path
from collections import defaultdict
from pyproj import Transformer
from shapely.geometry import LineString,mapping
p=Path('data/chennai/master');index=json.loads((p/'coastal-roads/index.json').read_text());fs=[f for chunk in index['files'] for f in json.loads((p/'coastal-roads'/chunk['path']).read_text())['features']];by_way={f['id']:f['properties'] for f in fs};pj=Transformer.from_crs(4326,32644,always_xy=True);graph=defaultdict(list);xy={};ll={};edge_way={};omr=[]
for f in fs:
 t=f['properties'];coords=f['geometry']['coordinates'];nodes=t['nodes'];xx,yy=pj.transform([c[0] for c in coords],[c[1] for c in coords]);
 for n,c,x,y in zip(nodes,coords,xx,yy):xy[n]=(x,y);ll[n]=c
 access=t.get('motorcar',t.get('motor_vehicle',t.get('vehicle',t.get('access'))))
 if access in ['no','private','military','agricultural','forestry','delivery']:continue
 if t.get('name') in ['Rajiv Gandhi IT Expressway','Rajiv Gandhi Salai','Old Mahabalipuram Road','Old Mahapalipuram Road'] and any(80.05<c[0]<80.3 and 12.5<c[1]<13.05 for c in coords):omr.extend(nodes)
 one=t.get('oneway:motor_vehicle',t.get('oneway'))
 if one is None:one='yes' if t.get('highway')=='motorway' or t.get('junction')=='roundabout' else 'no'
 if one in ['reversible','alternating']:continue
 for a,b in zip(nodes,nodes[1:]):
  d=math.dist(xy[a],xy[b])
  if one!='-1':graph[a].append((b,d,f['id']));edge_way[(a,b)]=f['id']
  if one not in ['yes','1','true']:graph[b].append((a,d,f['id']));edge_way[(b,a)]=f['id']
def preferred(tags,mode):
 name=tags.get('name','').lower();ref=tags.get('ref','').upper().replace(' ','')
 return (ref in ['SH49A','OMR'] or name in ['rajiv gandhi it expressway','rajiv gandhi salai','old mahabalipuram road','old mahapalipuram road']) if mode=='omr' else (ref in ['SH49','NH332A','NH32'] or name=='east coast road' or 'thoothukudi - tiruchendur - kanyakumari' in name)
def snap(c,mode):
 q=pj.transform(*c);eligible={n for f in fs if preferred(f['properties'],mode) for n in f['properties']['nodes'] if n in graph};return min(eligible,key=lambda n:math.dist(xy[n],q))
def path(a,b,mode):
 queue=[(0,a)];dist={a:0};prev={}
 while queue:
  d,n=heapq.heappop(queue)
  if d!=dist[n]:continue
  if n==b:
   route=[n];ways=[];real=0
   while n!=a:
    n,way,metres=prev[n];route.append(n);ways.append(way);real+=metres
   return real,list(reversed(route)),list(reversed(ways))
  for m,w,way in graph[n]:
   tags=by_way[way];penalty=1 if preferred(tags,mode) else 3 if tags.get('highway','').endswith('_link') else 50
   cost=d+w*penalty
   if cost<dist.get(m,math.inf):dist[m]=cost;prev[m]=(n,way,w);heapq.heappush(queue,(cost,m))
 return None,[],[]
results=[];features=[]
# Endpoints derive from named OMR ways; coast route anchors are declared study waypoints.
requests=[('OMR source-tag-preferred route',[ll[max(omr,key=lambda n:ll[n][1])],ll[min(omr,key=lambda n:ll[n][1])]],'Directed route preferring SH49A/OMR source names and refs, with real source connectors; official canonical membership still requires review'),('ECR source-tag-preferred coastal study path',[[80.259,12.986],[80.17,12.62],[79.83,11.98],[79.76,11.75],[79.84,11.41],[79.85,10.92],[79.84,10.77],[79.4,10.4],[79.02,9.74],[78.89,9.36],[78.15,8.81],[78.12,8.49],[77.55,8.09]],'Directed route preferring SH49/NH332A/NH32 and East Coast Road source names, with real source connectors; coastal anchors snap to preferred roads. NOT certified official canonical ECR.')]
for name,anchors,note in requests:
 mode='omr' if name.startswith('OMR') else 'ecr';nodes=[snap(c,mode) for c in anchors];route=[];way_ids=[];total=0;segments=[]
 for a,b in zip(nodes,nodes[1:]):
  d,part,part_ways=path(a,b,mode);segments.append({'from':a,'to':b,'length_m':d,'connected':bool(part)})
  if d is not None:total+=d;route.extend(part if not route else part[1:]);way_ids.extend(part_ways)
 result={'name':name,'note':note,'anchors':anchors,'snapped_nodes':nodes,'snap_displacements_m':[math.dist(xy[n],pj.transform(*c)) for n,c in zip(nodes,anchors)],'segments':segments,'measured_connected_segment_km':total/1000,'complete_path':all(s['connected'] for s in segments),'way_ids_per_edge':way_ids,'restriction_limits':'Basic access and one-way tags applied, including implicit motorway/roundabout direction. Reversible/alternating ways excluded. Turn restrictions and conditional restrictions are not modeled; not a certified driving itinerary.'};by_id={f['id']:f['properties'] for f in fs};membership={}
 for a,b,way in zip(route,route[1:],way_ids):
  tags=by_id[way];key=tags.get('ref','unreferenced')+' | '+tags.get('name','unnamed');membership[key]=membership.get(key,0)+math.dist(xy[a],xy[b])/1000
 result['preferred_source_tag_km']=sum(math.dist(xy[a],xy[b])/1000 for a,b,way in zip(route,route[1:],way_ids) if preferred(by_way[way],mode));result['distance_by_source_ref_and_name_km']=dict(sorted(membership.items(),key=lambda x:-x[1]));results.append(result)
 if route and result['complete_path']:features.append({'type':'Feature','properties':result,'geometry':mapping(LineString([ll[n] for n in route]))})
 print(name,total/1000,result['complete_path'],flush=True)
(p/'route-measurements.json').write_text(json.dumps(results,indent=2));(p/'measured-routes.geojson').write_text(json.dumps({'type':'FeatureCollection','features':features},separators=(',',':')))
