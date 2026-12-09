"""Explain unresolved vertical constraints with source topology and scaled maps."""
import json,pickle,math,bisect,heapq,hashlib,datetime
from pathlib import Path
from collections import defaultdict
from shapely.geometry import Point,box
from shapely.strtree import STRtree
from pyproj import Transformer
from PIL import Image,ImageDraw
R=Path(__file__).resolve().parents[2];E=R/'data/chennai/experiments/ribbon-elevations';D=R/'data/chennai/references/clearance';D.mkdir(parents=True,exist_ok=True);V=R/'data/chennai/validation'
roads=pickle.loads((E/'profile-cache.pkl').read_bytes())['roads'];byid={r['tags']['osm_id']:r for r in roads};coords={n:p for r in roads for n,p in zip(r['tags']['nodes'],r['xy'])};graph=defaultdict(list);tree=STRtree([r['centerline'] for r in roads]);inverse=Transformer.from_crs(32644,4326,always_xy=True)
for r in roads:
 for a,b,d0,d1,e0,e1 in zip(r['tags']['nodes'],r['tags']['nodes'][1:],r['distance'],r['distance'][1:],r['effective'],r['effective'][1:]):
  graph[a].append((b,max(0,d1-d0),max(0,e1-e0)));graph[b].append((a,max(0,d1-d0),max(0,e1-e0)))
def location(r,xy,effective=False):
 s=r['centerline'].project(Point(xy));i=min(len(r['xy'])-2,max(0,bisect.bisect_right(r['distance'],s)-1));d=r['effective'] if effective else r['distance']
 value=s-sum(max(0,min(s,b)-a) for a,b in r['flat_intervals'] if a<s) if effective else s
 return i,[(r['tags']['nodes'][i],max(0,value-d[i])),(r['tags']['nodes'][i+1],max(0,d[i+1]-value))]
def path_distance(a,b,xy,effective=False):
 _,start=location(a,xy,effective);_,end=location(b,xy,effective);goals=dict(end);dist=dict(start);queue=[(d,n) for n,d in start];heapq.heapify(queue);best=float('inf')
 while queue:
  d,n=heapq.heappop(queue)
  if d>dist[n] or d>best:continue
  if n in goals:best=min(best,d+goals[n])
  for other,real,eff in graph[n]:
   nd=d+(eff if effective else real)
   if nd<dist.get(other,float('inf')) and nd<best:dist[other]=nd;heapq.heappush(queue,(nd,other))
 return best
rows=[];violations=json.load(open(V/'ribbon-constrained-solver.json'))['violations']
for index,v in enumerate(violations):
 a,b=[byid[id] for id in v['ways']];xy=v['xy'];vectors=[];ends=[];shared=set(a['tags']['nodes'])&set(b['tags']['nodes'])
 for r in [a,b]:
  i,_=location(r,xy);p,q=r['xy'][i:i+2];d=math.dist(p,q);vectors.append(((q[0]-p[0])/d,(q[1]-p[1])/d));s=r['centerline'].project(Point(xy));ends.append(min(s,r['centerline'].length-s))
 dot=abs(sum(x*y for x,y in zip(*vectors)));angle=math.degrees(math.acos(min(1,max(0,dot))));real=path_distance(a,b,xy);effective=path_distance(a,b,xy,True)
 row={**v,'id':f'clearance-{index+1:02d}','source_crossing_angle_deg':angle,'distance_to_way_endpoint_m':ends,'shortest_source_graph_path_m':real,'shortest_profile_effective_path_m':effective,'height_difference_bound_at_6_percent_m':effective*.06,'nearest_shared_node_m':min((math.dist(xy,coords[n]) for n in shared),default=None),'tags':[{k:val for k,val in r['tags'].items() if k not in ['nodes','source','geometry_verified']} for r in [a,b]]}
 span=400;bounds=[xy[0]-span/2,xy[1]-span/2,xy[0]+span/2,xy[1]+span/2];region=box(*bounds);size=800
 def px(p):return ((p[0]-bounds[0])*size/span,(bounds[3]-p[1])*size/span)
 im=Image.new('RGB',(size,size+85),'#f3eddf');draw=ImageDraw.Draw(im)
 for j in tree.query(region,predicate='intersects'):
  r=roads[int(j)];draw.line([px(p) for p in r['xy']],fill='#b3bab2',width=3)
 for r,color in [(a,'#b04d44'),(b,'#386d9e')]:
  draw.line([px(p) for p in r['xy']],fill=color,width=5)
  for p in r['xy']:
   x,y=px(p)
   if 0<=x<=size and 0<=y<=size:draw.ellipse([x-2,y-2,x+2,y+2],fill=color)
 for n in shared:
  x,y=px(coords[n]);draw.ellipse([x-6,y-6,x+6,y+6],fill='#3c8e53')
 cx,cy=px(xy);draw.line([cx-8,cy-8,cx+8,cy+8],fill='#1c2922',width=3);draw.line([cx-8,cy+8,cx+8,cy-8],fill='#1c2922',width=3)
 draw.rectangle([0,size,size,size+85],fill='#fff9eb');draw.text((12,size+8),f'{row["id"]}: red {v["ways"][0]} | blue {v["ways"][1]} | green: shared nodes',fill='#294f42');draw.text((12,size+28),f'North up | EPSG:32644 | {span/size:.3f} m/pixel | 400 m square | OSM / ODbL',fill='#294f42');draw.text((12,size+48),f'Angle {angle:.1f} deg | real graph detour {real:.2f} m | effective {effective:.2f} m',fill='#294f42');draw.text((size-42,12),'N ^',fill='#294f42');im.save(D/(row['id']+'.png'))
 row['reference']={'source':'Pinned Geofabrik OpenStreetMap snapshot','snapshot':'2026-11-14T21:20:41Z','acquired':'2026-11-15','rendered':datetime.datetime.now(datetime.timezone.utc).isoformat(),'crs':'EPSG:32644','bounds_utm':bounds,'bbox_lonlat':list(inverse.transform_bounds(*bounds,densify_pts=21)),'metres_per_pixel':span/size,'orientation':'north-up','source_sha256':hashlib.sha256((R/'data/chennai/master/roads.geojson').read_bytes()).hexdigest(),'attribution':'© OpenStreetMap contributors / ODbL','role':'Source-only diagnostic; not a 3D/reference comparison or elevation survey'}
 (D/(row['id']+'.json')).write_text(json.dumps(row,indent=2));rows.append(row)
 print(row['id'],v['ways'],'angle',round(angle,1),'ends',list(map(lambda d:round(d,2),ends)),'graph',round(real,2),'effective',round(effective,2),flush=True)
(V/'ribbon-constraint-review.json').write_text(json.dumps({'status':'source review; no geometry changes','rows':rows},indent=2))
