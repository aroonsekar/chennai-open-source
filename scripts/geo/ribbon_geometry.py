"""Experimental per-way clipped ribbons. Never writes accepted world data."""
import math
from shapely.geometry import Polygon,Point,LineString
import numpy as np
from shapely import constrained_delaunay_triangles,make_valid,set_precision
from shapely.ops import unary_union
from ribbon_profiles import knots

def polygons(g):
 if g.geom_type=='Polygon':return [g]
 return [p for c in getattr(g,'geoms',[]) for p in polygons(c)]
def ribbon(road):
 points=knots(road);half=road['width']/2;sections=[];faces=[];covered=[];max_slope=0;bad=0
 closed=len(points)>3 and points[0][:2]==points[-1][:2]
 for i,(x,y,h) in enumerate(points):
  before=points[-2] if closed and i==0 else points[max(0,i-1)]
  after=points[1] if closed and i==len(points)-1 else points[min(len(points)-1,i+1)]
  a=(x-before[0],y-before[1]);b=(after[0]-x,after[1]-y)
  if math.hypot(*a)<1e-8:a=b
  if math.hypot(*b)<1e-8:b=a
  da=math.hypot(*a);db=math.hypot(*b)
  if min(da,db)<1e-8:sections.append(None);continue
  na=(-a[1]/da,a[0]/da);nb=(-b[1]/db,b[0]/db);mx=na[0]+nb[0];my=na[1]+nb[1];dm=math.hypot(mx,my)
  if dm<1e-6:mx,my=nb
  else:mx/=dm;my/=dm
  den=mx*nb[0]+my*nb[1];offset=min(half*4,half/max(.01,den))
  sections.append(((x+mx*offset,y+my*offset,h),(x-mx*offset,y-my*offset,h)))
 footprint=road['buffer']
 for i in range(len(points)-1):
  if sections[i] is None or sections[i+1] is None:continue
  a,b=sections[i];c,d=sections[i+1]
  for tri in [(a,b,c),(b,d,c)]:
   p,q,r=tri;dx=q[0]-p[0];dy=q[1]-p[1];ex=r[0]-p[0];ey=r[1]-p[1];det=dx*ey-dy*ex
   if abs(det)<1e-8:continue
   ux=((q[2]-p[2])*ey-(r[2]-p[2])*dy)/det;uy=(dx*(r[2]-p[2])-ex*(q[2]-p[2]))/det
   clipped=Polygon([(v[0],v[1]) for v in tri]).intersection(footprint)
   for poly in polygons(clipped):
    if poly.area<1e-8:continue
    covered.append(poly)
    for face in constrained_delaunay_triangles(poly).geoms:
     xyz=[(x,y,p[2]+ux*(x-p[0])+uy*(y-p[1])) for x,y in list(face.exterior.coords)[:3]]
     faces.append(xyz)
     if face.area>.01:
      slope=math.hypot(ux,uy);max_slope=max(max_slope,slope);bad+=slope>.10001
 # Round caps and bevel remnants share the nearest station height; they must be
 # checked for edge-height continuity separately before any promotion.
 ribbon_faces=len(faces)
 remaining=footprint.difference(unary_union(covered)) if covered else footprint
 # Collapse sub-grid overlay slivers before triangulation. Rounding individual
 # triangle vertices later can inflate a nanometre-wide 300 m sliver into a
 # steep face with conflicting station heights. The declared XY grid is 1 mm.
 remaining=set_precision(remaining,.001)
 center=LineString([(x,y) for x,y,h in points]);stations=[0,*np.cumsum([math.hypot(b[0]-a[0],b[1]-a[1]) for a,b in zip(points,points[1:])])]
 def cap_height(x,y):return float(np.interp(center.project(Point(x,y)),stations,[p[2] for p in points]))
 for poly in polygons(remaining):
  if poly.area<1e-8:continue
  for face in constrained_delaunay_triangles(poly).geoms:faces.append([(x,y,cap_height(x,y)) for x,y in list(face.exterior.coords)[:3]])
 return faces,{'ribbon_face_count':ribbon_faces,'max_triangle_slope':max_slope,'triangles_over_10_percent':bad,'cap_remnant_area_m2':remaining.area}


def generation_signature(profile_path):
 """Invalidate resumable measurements when any geometry recipe or profile changes."""
 import hashlib
 from pathlib import Path
 h=hashlib.sha256()
 with open(profile_path,'rb') as f:h.update(hashlib.file_digest(f,'sha256').digest())
 for name in ['ribbon_geometry.py','ribbon_profiles.py','junction_geometry.py','experiment_ribbon_roads.py','derived_layers.py']:
  h.update((Path(__file__).parent/name).read_bytes())
 return h.hexdigest()
