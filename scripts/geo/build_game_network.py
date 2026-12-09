"""Derive game-only directed navigation from pinned OSM nodes; never edit world geometry."""
import json,gzip,math,hashlib,time
from collections import Counter
from pathlib import Path
import numpy as np
from scipy.sparse import csr_matrix
from scipy.sparse.csgraph import connected_components,dijkstra
from shapely.geometry import shape,Point,LineString,mapping
from shapely.ops import transform,unary_union
from shapely.strtree import STRtree
from pipeline_scope import ROOT,PROJECT
from parameters import length,number
read=lambda p:json.loads(p.read_text());M=ROOT/'data/chennai/master';O=ROOT/'data/chennai/gameplay';P=ROOT/'public/world/gameplay';O.mkdir(exist_ok=True);P.mkdir(exist_ok=True);started=time.monotonic();origin=[418000,1444000]
focus=read(ROOT/'data/chennai/focus/central-neighbourhoods/focus.json');scope=shape(read(ROOT/'data/chennai/focus/central-neighbourhoods/boundary-projected.geojson')['geometry']);archive=read_gz=json.load(gzip.open(M/'road-profiles.json.gz'));assert archive['source_roads_sha256']==hashlib.sha256((M/'roads.geojson').read_bytes()).hexdigest()
buildings=[]
for f in read(M/'buildings.geojson')['features']:
 tags=f['properties']
 if tags.get('building')=='roof' or length(tags.get('min_height','0'),0)>3:continue
 g=transform(PROJECT.transform,shape(f['geometry']))
 if g.intersects(scope):buildings.append(g)
tree=STRtree(buildings);excluded=Counter();nodes=[];heights=[];keys={};ways=[];edges=[];candidates=[]
def node(key,x,y,height):
 if key not in keys:keys[key]=len(nodes);nodes.append([round(x-origin[0],3),round(origin[1]-y,3)]);heights.append(round(height+.12,4))
 return keys[key]
def clear(line,radius):
 for i in tree.query(line.buffer(radius)):
  if line.distance(buildings[int(i)])<radius:return False
 return True
for road in archive['roads']:
 tags=road['tags'];name=tags.get('name','');kind=tags.get('highway','');sid=tags['osm_id']
 if kind in ['motorway','motorway_link','construction','proposed'] or any(tags.get(k) in ['no','private','agricultural','forestry'] for k in ['access','vehicle','motor_vehicle','motorcar']) or tags.get('oneway') in ['reversible','alternating']:
  excluded['restricted_ways']+=1;continue
 if road['width']<3.2:excluded['narrow_ways']+=1;continue
 direction=-1 if tags.get('oneway')=='-1' else 1 if tags.get('oneway') in ['yes','1','true'] or tags.get('junction')=='roundabout' and tags.get('oneway')!='no' else 0
 wi=len(ways);ways.append({'id':sid,'name':name or kind.replace('_',' ')+' road','width':road['width'],'oneway':direction,'highway':kind})
 for i,(a,b) in enumerate(zip(road['xy'],road['xy'][1:])):
  segment=LineString([a,b]);dist=segment.length
  if dist<.05 or not scope.covers(segment):continue
  # Navigation excludes known footprint obstructions. Source roads/buildings stay unchanged.
  if not clear(segment,1.18):excluded['building_obstructed_segments']+=1;continue
  count=max(1,math.ceil(dist/25));previous=None
  for j in range(count+1):
   t=j/count;x=a[0]+(b[0]-a[0])*t;y=a[1]+(b[1]-a[1])*t
   key=str(tags['nodes'][i if j==0 else i+1]) if j in [0,count] else f'{sid}:{i}:{j}/{count}'
   station=road["distance"][i]+t*dist;effective=station-sum(max(0,min(station,end)-begin) for begin,end in road["flat_intervals"] if begin<station);height=float(np.interp(effective,road["effective"],road["heights"]));idx=node(key,x,y,height)
   if previous is not None:edges.append([previous,idx,wi,direction])
   previous=idx
   # Height above was sampled from the accepted continuous profile.
   if name and j not in [0,count] and abs(height)<.1 and tags.get('bridge') not in ['yes','viaduct'] and tags.get('tunnel') not in ['yes','building_passage'] and road['width']>=5 and clear(Point(x,y),2):candidates.append((idx,wi,[x,y]))
rs=[];cs=[]
for a,b,wi,d in edges:
 if d>=0:rs.append(a);cs.append(b)
 if d<=0:rs.append(b);cs.append(a)
graph=csr_matrix((np.ones(len(rs)),(rs,cs)),shape=(len(nodes),len(nodes)));components,labels=connected_components(graph,directed=True,connection='strong');largest=Counter(labels).most_common(1)[0][0];keep={i for i,l in enumerate(labels) if l==largest};edges=[e for e in edges if e[0] in keep and e[1] in keep];used=sorted({i for e in edges for i in e[:2]});remap={old:i for i,old in enumerate(used)};way_ids=sorted({e[2] for e in edges});wmap={old:i for i,old in enumerate(way_ids)};edges=[[remap[a],remap[b],wmap[w],d] for a,b,w,d in edges];nodes=[nodes[i] for i in used];heights=[heights[i] for i in used];ways=[ways[i] for i in way_ids];candidates=[(remap[i],wmap[w],xy) for i,w,xy in candidates if i in remap and w in wmap]
# First ride follows a short unobstructed South Mada Street segment; later rides randomise reachable stops.
intro=[c for c in candidates if ways[c[1]]['id']=='w23901332'];assert len(intro)>=2
intro.sort(key=lambda c:c[2][0]);first=intro[1];second=intro[-2];assert math.dist(first[2],second[2])>70
selected=[first,second]
for area in focus['areas']:
 options=sorted(candidates,key=lambda c:math.dist(c[2],area['xy']))
 for c in options:
  if all(math.dist(c[2],p[2])>100 for p in selected):selected.append(c);break
# Additional local stops make repeat rides short enough for a calming browser session.
for c in sorted(candidates,key=lambda c:(c[2][0],c[2][1])):
 if all(math.dist(c[2],p[2])>180 for p in selected):selected.append(c)
stops=[]
for i,wi,xy in selected:
 area=min(focus['areas'],key=lambda a:math.dist(xy,a['xy']));stops.append({'node':i,'way':wi,'name':ways[wi]['name'],'area':area['name'].split(' (')[0],'xy':nodes[i],'source_way':ways[wi]['id'],'height':heights[i]})
# Initial car is one source-connected node before the first stop, facing it.
s=nodes[first[0]];target=nodes[second[0]];neighbors=[e[1] if e[0]==first[0] else e[0] for e in edges if first[0] in e[:2] and e[2]==first[1]];other=min(neighbors,key=lambda i:(nodes[i][0]-s[0])*(target[0]-s[0])+(nodes[i][1]-s[1])*(target[1]-s[1]));o=nodes[other];dist=math.dist(s,o);spawn=[s[0]+(o[0]-s[0])*9/dist,s[1]+(o[1]-s[1])*9/dist];yaw=math.atan2(spawn[0]-s[0],spawn[1]-s[1])
# Verify each neighbourhood has an actual generated pickup within a useful distance.
coverage=[]
for area in focus['areas']:
 nearest=min(stops,key=lambda s:math.dist([origin[0]+s['xy'][0],origin[1]-s['xy'][1]],area['xy']));distance=math.dist([origin[0]+nearest['xy'][0],origin[1]-nearest['xy'][1]],area['xy']);coverage.append({'area':area['name'],'nearest_stop_m':distance,'stop':nearest['name']});assert distance<650,(area['name'],distance)
out={'version':1,'crs':'EPSG:32644','origin':origin,'nodes':nodes,'elevations':heights,'ways':ways,'edges':edges,'stops':stops,'intro':[0,1],'spawn':{'x':spawn[0],'z':spawn[1],'yaw':yaw},'boundary':[[[round(x-origin[0],3),round(origin[1]-y,3)] for x,y in scope.exterior.coords]],'attribution':'© OpenStreetMap contributors / ODbL','note':'Game navigation only. Source one-way/access tags applied; turn restrictions and live traffic not included. Pickup markers and fares are game design, not real businesses or transport advice. Buildings/roads are not moved.'}
encoded=json.dumps(out,separators=(',',':')).encode();(P/'network.json').write_bytes(encoded);(P/'network.json.gz').write_bytes(gzip.compress(encoded,mtime=0));report={'source_snapshot':'2026-11-14T21:20:41Z','source_roads_sha256':archive['source_roads_sha256'],'profile_archive_sha256':hashlib.sha256((M/'road-profiles.json.gz').read_bytes()).hexdigest(),'network_sha256':hashlib.sha256(encoded).hexdigest(),'nodes':len(nodes),'edges':len(edges),'ways':len(ways),'stops':len(stops),'excluded':dict(excluded),'source_directed_components_before_main_selection':components,'selected_component':'Largest strongly connected component after access/narrow/footprint filters','areas':coverage,'raw_bytes':len(encoded),'gzip_bytes':(P/'network.json.gz').stat().st_size,'seconds':time.monotonic()-started,'intro_stop_distance_m':math.dist(first[2],second[2]),'limits':out['note']};(O/'network-report.json').write_text(json.dumps(report,indent=2));print(json.dumps(report,indent=2))
