"""Distinguish a source junction from another crossing of the same OSM ways."""
from shapely.geometry import Point

def connected_patches(a,b):
 shared=set(a['tags']['nodes'])&set(b['tags']['nodes'])
 points={n:Point(p) for n,p in zip(a['tags']['nodes'],a['xy']) if n in shared}
 overlap=a['buffer'].intersection(b['buffer'])
 patches=[overlap] if overlap.geom_type=='Polygon' else [p for p in getattr(overlap,'geoms',[]) if p.geom_type=='Polygon']
 # Sharing a node does not require an entire long parallel overlap to be
 # flat. Restrict the inferred blending region to two local road widths.
 # Remaining overlaps retain independent road profiles and are audited as
 # non-junction overlaps, including the separate centreline-clearance check.
 out=[]
 radius=2*max(a['width'],b['width'])
 for patch in patches:
  for n,point in points.items():
   if not patch.buffer(.00001).covers(point):continue
   clipped=patch.intersection(point.buffer(radius,quad_segs=16))
   pieces=[clipped] if clipped.geom_type=='Polygon' else [p for p in getattr(clipped,'geoms',[]) if p.geom_type=='Polygon']
   for piece in pieces:
    if piece.buffer(.00001).covers(point):out.append((piece,[n]))
 return out
