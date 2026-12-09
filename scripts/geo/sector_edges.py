"""Polygonal coverage and shared covered edges, in projected metres.
Line-only contact with an adjacent tile is not acquired area in that tile.
Coverage fidelity must be checked independently before masking seam comparisons.
"""
from shapely.geometry import Polygon,LineString,GeometryCollection,box
from shapely.ops import unary_union

def polygons(g):
 if g.geom_type=='Polygon':yield g
 else:
  for item in getattr(g,'geoms',[]):yield from polygons(item)

def cell_coverage(scope,bounds):
 clipped=box(*bounds).intersection(scope)
 if clipped.geom_type=='Polygon':return clipped
 parts=list(polygons(clipped))
 # Preserve ordered rings for already valid single polygons; union can change
 # their serialization without changing geographic coverage.
 return parts[0] if len(parts)==1 else unary_union(parts)

def world_coverage(data):
 ox,oy=data['origin']
 return unary_union([Polygon([(ox+x,oy-z) for x,z in rings[0]], [[(ox+x,oy-z) for x,z in ring] for ring in rings[1:]]) for rings in data['coverage']])

def common_edge(a,b,side):
 ox,oy=a['origin'];coords={'west':[(ox,oy-2000),(ox,oy)],'east':[(ox+2000,oy-2000),(ox+2000,oy)],'north':[(ox,oy),(ox+2000,oy)],'south':[(ox,oy-2000),(ox+2000,oy-2000)]}[side]
 return LineString(coords).intersection(world_coverage(a)).intersection(world_coverage(b))

def height_mask(edge,side):
 axis=1 if side in ['west','east'] else 0
 def lines(g):
  if g.geom_type=='LineString':yield g
  else:
   for item in getattr(g,'geoms',[]):yield from lines(item)
 masks=[]
 for part in lines(edge):
  if part.length<1e-8:continue
  values=[p[axis] for p in part.coords];masks.append(box(min(values),-1e6,max(values),1e6))
 return unary_union(masks) if masks else GeometryCollection()
