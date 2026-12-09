"""Coastline-derived sea, classified from OSM's land-left/water-right direction.
Polygonize in a single projected envelope, then clip to irregular acquisition
coverage. Never identify sea using the global eastern extent of a batch face.
"""
import math
from shapely.geometry import box,Point,LineString
from shapely.ops import polygonize,unary_union
from shapely import union_all,STRtree

def polygons(g):
 if g.is_empty:return []
 if g.geom_type=='Polygon':return [g]
 return [p for c in getattr(g,'geoms',[]) for p in polygons(c)]
def lines(g):
 if g.geom_type=='LineString':return [g]
 return [p for c in getattr(g,'geoms',[]) for p in lines(c)]
def sea_from_coastline(coastlines,scope):
 envelope=box(*scope.bounds)
 coast=unary_union([g.intersection(envelope) for g in coastlines])
 if coast.is_empty:raise ValueError('No source coastline crosses the acquisition envelope')
 faces=list(polygonize(union_all([envelope.boundary,coast],grid_size=.001)))
 tree=STRtree(faces);votes=[set() for _ in faces]
 for source in coastlines:
  for line in lines(source):
   for a,b in zip(line.coords,list(line.coords)[1:]):
    dx,dy=b[0]-a[0],b[1]-a[1];length=math.hypot(dx,dy)
    if length<.01:continue
    clipped=LineString([a,b]).intersection(envelope.buffer(-.01))
    if clipped.is_empty or clipped.length<.01:continue
    midpoint=clipped.interpolate(.5,normalized=True);mx,my=midpoint.x,midpoint.y
    # Only probes away from the outer closure; no boundary extrapolation.
    for sign,side in [(1,'sea'),(-1,'land')]:
     p=Point(mx+sign*dy/length*.05,my-sign*dx/length*.05)
     if not envelope.buffer(-.01).covers(p):continue
     for i in tree.query(p,predicate='within'):votes[int(i)].add(side)
 sea=[]
 for face,side in zip(faces,votes):
  if not face.intersects(scope) or face.intersection(scope).area<.01:continue
  if len(side)!=1:raise ValueError(f'Unclassified/inconsistent coastline face: {side}, area {face.area}')
  if side=={'sea'}:sea.extend(polygons(face.intersection(scope)))
 if not sea:raise ValueError('No sea face established by directed source coastline')
 return sea
