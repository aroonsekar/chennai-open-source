"""Experimental source-topology profiles with flat join regions.
Source XY and node connectivity never change. Elevation remains a visual inference.
"""
import math
from collections import defaultdict
import numpy as np
from shapely.geometry import Point,LineString
from elevation import nominal_height,propagate
from parameters import length,number
from junction_geometry import connected_patches
WIDTHS={'motorway':16,'trunk':14,'primary':12,'secondary':10,'tertiary':8,'residential':6,'unclassified':6,'service':4,'living_street':5}
def width(tags):
 if tags.get('width'):return max(2,min(40,length(tags['width'],6)))
 if tags.get('lanes'):return max(3,min(40,number(tags['lanes'],2)*3.2))
 return WIDTHS.get(tags.get('highway','').replace('_link',''),6)
def solve(roads,slope=.04):
 coords={};adjacent=defaultdict(set);halfwidth=defaultdict(float);ends=set()
 for road in roads:
  xy=road['xy'];ns=road['tags']['nodes'];w=road['width']/2
  ends.update([ns[0],ns[-1]])
  for n,p in zip(ns,xy):coords[n]=p;halfwidth[n]=max(halfwidth[n],w)
  for a,b in zip(ns,ns[1:]):adjacent[a].add(b);adjacent[b].add(a)
 radii={}
 for n,neighbors in adjacent.items():
  vectors=[]
  for other in neighbors:
   dx=coords[other][0]-coords[n][0];dy=coords[other][1]-coords[n][1];d=math.hypot(dx,dy)
   if d<1e-6:continue
   vectors.append((dx/d,dy/d))
  minimum_sin=1;sharp=False;curve_margin=0
  for i,a in enumerate(vectors):
   for b in vectors[i+1:]:
    dot=max(-1,min(1,a[0]*b[0]+a[1]*b[1]));sine=abs(a[0]*b[1]-a[1]*b[0])
    if dot>-.98:minimum_sin=min(minimum_sin,max(.1,sine))
    sharp|=dot>-.866
    curve_margin=max(curve_margin,min(halfwidth[n]*4,halfwidth[n]*math.sqrt(max(0,1+dot)/max(.0001,1-dot))))
  # A miter cross-section projects along the road at a bend. Flatten that
  # footprint so an inserted ramp boundary cannot cut through the join.
  if curve_margin>.00001:radii[n]=curve_margin+.002
  if n in ends or len(neighbors)>2 or sharp:radii[n]=max(radii.get(n,0),min(40,halfwidth[n]/minimum_sin))
 # Width buffers at acute junctions can overlap beyond the analytic miter.
 # Flatten only the connected overlap containing the actual shared OSM node;
 # a separate crossing of these ways does not become a junction.
 incidence=defaultdict(list);extra=defaultdict(list);pairs=set();overlap_joins=0
 for i,road in enumerate(roads):
  road['centerline']=LineString(road['xy'])
  for n in set(road['tags']['nodes']):incidence[n].append(i)
 for n,indices in incidence.items():
  for ia,a in enumerate(indices):
   for b in indices[ia+1:]:
    key=(min(a,b),max(a,b))
    if key in pairs:continue
    pairs.add(key);ra,rb=roads[a],roads[b]
    for patch,connected in connected_patches(ra,rb):
     overlap_joins+=1
     for index,road in [(a,ra),(b,rb)]:
      ss=[road['centerline'].project(Point(x,y)) for x,y in patch.exterior.coords]
      ss.extend(road['centerline'].project(Point(coords[node])) for node in connected)
      extra[index].append((max(0,min(ss)-.002),min(road['centerline'].length,max(ss)+.002)))
 graph=defaultdict(list);up={};down={} 
 for road_index,road in enumerate(roads):
  xy=road['xy'];ns=road['tags']['nodes'];dist=[0,*np.cumsum([math.dist(a,b) for a,b in zip(xy,xy[1:])])];total=dist[-1];intervals=list(extra[road_index])
  for n,s in zip(ns,dist):
   if n in radii:intervals.append((max(0,s-radii[n]),min(total,s+radii[n])))
  merged=[]
  for a,b in sorted(intervals):
   if merged and a<=merged[-1][1]:merged[-1]=(merged[-1][0],max(b,merged[-1][1]))
   else:merged.append((a,b))
  def effective(s):return s-sum(max(0,min(s,b)-a) for a,b in merged if a<s)
  ds=[effective(float(s)) for s in dist];road['distance']=dist;road['effective']=ds;road['flat_intervals']=merged
  for a,b,d0,d1 in zip(ns,ns[1:],ds,ds[1:]):
   distance=max(0,d1-d0);graph[a].append((b,distance));graph[b].append((a,distance))
  h=nominal_height(road['tags'])
  if h:
   seeds=up if h>0 else down
   for n in ns:seeds[n]=max(seeds.get(n,0),abs(h))
 positive=propagate(up,graph,slope);negative=propagate(down,graph,slope);heights={n:positive.get(n,0)-negative.get(n,0) for n in coords}
 maximum=0;affected=0
 for road in roads:
  road['heights']=[heights[n] for n in road['tags']['nodes']]
  if any(abs(h)>.0001 for h in road['heights']):affected+=1
  for a,b,h0,h1 in zip(road['xy'],road['xy'][1:],road['heights'],road['heights'][1:]):
   d=math.dist(a,b)
   if d>1e-6:maximum=max(maximum,abs(h1-h0)/d)
 return {'source_nodes':len(coords),'source_connected_overlap_patches':overlap_joins,'flat_join_nodes':len(radii),'affected_ways':affected,'max_source_edge_slope':maximum,'inference':'5 m per bridge layer / -4 m per tunnel layer; 4% profile falloff outside flat joins. No surveyed elevations. Mesh experiment only.'}
def knots(road):
 distances=road['distance'];intervals=road['flat_intervals'];raw=sorted(set([float(s) for s in distances]+[s for ab in intervals for s in ab]));positions=[]
 for s in raw:
  if not positions or s-positions[-1]>.0001:positions.append(s)
 effective=lambda s:s-sum(max(0,min(s,b)-a) for a,b in intervals if a<s)
 x=[p[0] for p in road['xy']];y=[p[1] for p in road['xy']]
 return [(float(np.interp(s,distances,x)),float(np.interp(s,distances,y)),float(np.interp(effective(s),road['effective'],road['heights']))) for s in positions]
