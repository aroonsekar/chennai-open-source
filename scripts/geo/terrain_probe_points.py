"""Deterministic actual-data ground/portal probes for the terrain experiment."""
import json,pickle,math
from pathlib import Path
from shapely.geometry import Polygon,Point,LineString
from shapely.ops import unary_union
from mesh_encoding import triangles
from terrain_approaches import geometry,polygons
from pipeline_scope import profile_settings
R=Path(__file__).resolve().parents[2];CONFIG=profile_settings();D=CONFIG['experiment']/'terrain-pilot';manifest=json.load(open(D/'manifest.json'));roads=pickle.loads((D.parent/'constrained-profile-cache.pkl').read_bytes())['roads'];rows={};data_by_id={};by_node={};unconnected=[]
for road in roads:
 for i,node in enumerate(road['tags']['nodes']):by_node.setdefault(node,[]).append((road,i))
for s in manifest['sectors']:
 data=json.load(open(D/(s['id']+'.json')));data_by_id[s['id']]=data
 if not data.get('terrainSurface'):continue
 coverage=unary_union([geometry(r) for r in data['coverage']]);ground=unary_union([geometry(r) for r in data['terrainSurface']]);cuts=coverage.difference(ground);points=[list(p.representative_point().coords)[0] for p in polygons(cuts) if p.area>.05]
 extra=[]
 for layer in data['roadMesh']:
  for tri in triangles(layer):
   if max(p[1] for p in tri)>=-.26:continue
   x=sum(p[0] for p in tri)/3;z=sum(p[2] for p in tri)/3
   if cuts.contains(Point(x,z)):extra.append((x,z))
 if extra:points+=extra[::max(1,len(extra)//40)][:40]
 rows[s['id']]={'id':s['id'],'cut_samples':points,'portals':[]}
for r in roads:
 if r['tags'].get('tunnel') in [None,'no','building_passage']:continue
 for end,neighbor in [(0,1),(-1,-2)]:
  x,y=r['xy'][end];qx,qy=r['xy'][neighbor];distance=math.hypot(qx-x,qy-y)
  if distance<.001:continue
  dx,dy=(qx-x)/distance,(qy-y)/distance;id=f'utm44-{math.floor(x/2000)}-{math.floor(y/2000)}'
  if id not in rows:continue
  data=data_by_id[id];ox,oy=data['origin'];local=(x-ox,oy-y);coverage=unary_union([geometry(rr) for rr in data['coverage']])
  if not coverage.buffer(-5).contains(Point(local)):continue
  node=r['tags']['nodes'][end];height=r['heights'][end]+.12+1.5
  # Follow actual source approaches. A straight extrapolation can leave the
  # mapped road at T junctions and falsely hit a legitimate retaining wall.
  paths=[]
  for other,index in by_node[node]:
   if other is r:continue
   for coords in [other['xy'][:index+1][::-1],other['xy'][index:]]:
    if len(coords)>1:paths.append(coords)
  if not paths:unconnected.append({'way':r['tags']['osm_id'],'node':node,'reason':'No other extracted driveable source way connects at this endpoint; outside approach is not certified.'})
  paths.append(r['xy'] if end==0 else r['xy'][::-1])
  for coords in paths:
   path=LineString(coords);previous=path.interpolate(0)
   for distance in range(1,5):
    current=path.interpolate(min(distance,path.length));ax,ay=previous.x,previous.y;bx,by=current.x,current.y;length=math.hypot(bx-ax,by-ay)
    if length>.001:rows[id]['portals'].append({'way':r['tags']['osm_id'],'node':node,'start':[ax-ox,height,oy-ay],'direction':[(bx-ax)/length,0,-(by-ay)/length],'length':length,'road_height':r['heights'][end]+.12})
    previous=current
report={'rows':list(rows.values()),'unconnected_source_ends':unconnected,'method':'Source tunnel endpoints and connected source approaches, sampled in 1 m horizontal segments up to 4 m along their real lines at 1.5 m above inferred endpoint road height. No extrapolation across T junctions. Downward samples in rendered terrain openings.'};(CONFIG['validation']/'terrain-probes.json').write_text(json.dumps(report,indent=2));print('Terrain probes',len(rows),sum(len(r['cut_samples']) for r in rows.values()),sum(len(r['portals']) for r in rows.values()))
