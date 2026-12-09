"""OSM-node topology and exact-scope clipping. No geometric-crossing joins."""
import hashlib,math
from collections import defaultdict,Counter
from shapely.geometry import LineString,Point
from shapely import intersection
CLIP_GRID_M=1e-6
class RoadGraph:
 def __init__(self):self.parent={};self.edges=[];self.coordinates={}
 def find(self,node):
  self.parent.setdefault(node,node)
  while self.parent[node]!=node:self.parent[node]=self.parent[self.parent[node]];node=self.parent[node]
  return node
 def add(self,a,b,way,xy_a,xy_b):
  self.parent[self.find(a)]=self.find(b);self.edges.append((a,b,way));self.coordinates[a]=xy_a;self.coordinates[b]=xy_b
 def components(self):
  groups=defaultdict(lambda:{'nodes':set(),'ways':set(),'edges':0})
  for a,b,way in self.edges:
   g=groups[self.find(a)];g['nodes'].update([a,b]);g['ways'].add(way);g['edges']+=1
  out=[]
  for g in groups.values():
   g['id']='component-'+hashlib.sha256('\n'.join(sorted(g['nodes'])).encode()).hexdigest()[:16];out.append(g)
  return sorted(out,key=lambda g:(-len(g['nodes']),g['id']))
 def degree(self):return Counter(n for a,b,_ in self.edges for n in [a,b])
def lines(g):
 if g.geom_type=='LineString':yield g
 elif hasattr(g,'geoms'):
  for part in g.geoms:yield from lines(part)
def add_way(full,visible,way,nodes,xy,scope):
 if len(nodes)!=len(xy):raise ValueError('Node/coordinate mismatch')
 for k,(a,b,p,q) in enumerate(zip(nodes,nodes[1:],xy,xy[1:])):
  a,b=f'n{a}',f'n{b}';full.add(a,b,way,p,q)
  if math.dist(p,q)<1e-9:
   if scope.covers(Point(p)):visible.add(a,b,way,p,q)
   continue
  segment=LineString([p,q])
  # Robust overlay: sub-nanometre seams in unions of projected acquisition
  # polygons can make ordinary GEOS intersection discard a complete edge.
  # A 1 micrometre processing grid affects clipping only, never source XY.
  for part in lines(intersection(segment,scope,grid_size=CLIP_GRID_M)):
   if part.length<1e-7:continue
   ids=[];ends=[]
   for raw in [part.coords[0],part.coords[-1]]:
    if math.dist(raw,p)<2*CLIP_GRID_M:node,point=a,p
    elif math.dist(raw,q)<2*CLIP_GRID_M:node,point=b,q
    else:
     point=segment.interpolate(segment.project(Point(raw))).coords[0]
     # Adjacent pieces of this same source edge share a clipping endpoint.
     # Never merge coincident coordinates belonging to different source edges.
     node=f'boundary:{way}:{k}:{point[0]:.6f}:{point[1]:.6f}'
    ids.append(node);ends.append(point)
   visible.add(*ids,way,*ends)



def shortest_undirected(graph,starts,targets):
 """Evidence path only: does not apply traffic/access/turn permissions."""
 import heapq
 adjacent=defaultdict(list)
 for a,b,way in graph.edges:
  distance=math.dist(graph.coordinates[a],graph.coordinates[b]);adjacent[a].append((b,way,distance));adjacent[b].append((a,way,distance))
 distances={n:0 for n in starts if n in graph.parent};previous={n:None for n in distances};queue=[(0,n) for n in sorted(distances)];heapq.heapify(queue);found=None
 while queue:
  distance,n=heapq.heappop(queue)
  if distance!=distances[n]:continue
  if n in targets:found=n;break
  for other,way,length in adjacent[n]:
   cost=distance+length
   if cost<distances.get(other,float('inf')):
    distances[other]=cost;previous[other]=(n,way);heapq.heappush(queue,(cost,other))
 if found is None:return None
 nodes=[found];ways=[];length=distances[found]
 while previous[found] is not None:
  found,way=previous[found];nodes.append(found);ways.append(way)
 nodes.reverse();ways.reverse()
 return {'nodes':nodes,'edge_way_ids':ways,'length_m':length,'coordinates':[graph.coordinates[n] for n in nodes]}
