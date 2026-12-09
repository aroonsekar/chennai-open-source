"""Source-constrained, inferred terrain openings for negative road approaches.
Mapped tunnel ways keep their roof. No source XY is moved. Pilot output stays
separate from both accepted data and the validated road-profile dataset.
"""
import json,sys,math,pickle
from pathlib import Path
from shapely.geometry import Polygon,Point,LineString,shape
from shapely.ops import unary_union,transform
from shapely import set_precision,constrained_delaunay_triangles
from shapely.strtree import STRtree
from mesh_encoding import triangles,pack
from geometry_metrics import floating,missing_area
from derived_layers import clear_terrain
from ribbon_geometry import polygons
from pipeline_scope import profile_settings
GROUND=-.25

def clip_below(tri,level=GROUND):
 out=[]
 for a,b in zip(tri,tri[1:]+tri[:1]):
  if a[1]<level:out.append(a)
  if (a[1]<level)!=(b[1]<level):
   t=(level-a[1])/(b[1]-a[1]);out.append([a[j]+t*(b[j]-a[j]) for j in range(3)])
 return out

def surface_height(tri,x,z):
 a,b,c=tri;dx,dz=b[0]-a[0],b[2]-a[2];ex,ez=c[0]-a[0],c[2]-a[2];det=dx*ez-dz*ex
 if abs(det)<1e-10:return min(p[1] for p in tri)
 return a[1]+((b[1]-a[1])*ez-(c[1]-a[1])*dz)/det*(x-a[0])+(dx*(c[1]-a[1])-ex*(b[1]-a[1]))/det*(z-a[2])

def geometry(rings):return Polygon(rings[0],rings[1:])
def rings(g):return [[[round(x,3),round(z,3)] for x,z in r.coords] for r in [g.exterior,*g.interiors]]

def prepare(data,tunnel_roof):
 clear_terrain(data)
 coverage=unary_union([geometry(r) for r in data['coverage']]);negative=[];source_triangles=[]
 for layer in data.get('roadMesh',[]):
  for tri in triangles(layer):
   cut=clip_below(tri)
   if len(cut)<3:continue
   g=Polygon([(p[0],p[2]) for p in cut])
   if g.area<1e-8:continue
   negative.append(g);source_triangles.append(tri)
 if not negative:return data,{'id':data['id'],'cut_area_m2':0,'wall_triangles':0}
 tree=STRtree(negative);depressed=unary_union(negative);cuts=set_precision(depressed.difference(tunnel_roof).intersection(coverage),.001);ground=set_precision(coverage.difference(cuts),.001)
 data['terrainSurface']=[rings(g) for g in polygons(ground)];data['groundSurfaceCuts']={}
 # Earcut can bridge across narrow boundary-attached notches. GEOS constrained
 # triangulation preserves the polygon boundary and every interior opening.
 mesh=[]
 for tri in constrained_delaunay_triangles(ground).geoms:
  for x,z in list(tri.exterior.coords)[:3]:mesh.extend([x,GROUND,z])
 data['terrainMesh']=[pack({'positions':mesh,'color':'#e8e1cb'})]
 for index,s in enumerate(data['surfaces']):
  if s['kind']!='parks':continue
  g=geometry(s['rings'])
  if g.intersects(cuts):data['groundSurfaceCuts'][str(index)]=[rings(p) for p in polygons(set_precision(g.difference(cuts),.001))]
 def bottom(x,z):
  p=Point(x,z);near=tree.query(p.buffer(.003),predicate='intersects')
  if not len(near):near=[int(tree.nearest(p))]
  return min(GROUND,min(surface_height(source_triangles[int(i)],x,z) for i in near))
 walls=[];portals=0;tile_edges=0;roof_margin=tunnel_roof.buffer(.003)
 for poly in polygons(cuts):
  for ring in [poly.exterior,*poly.interiors]:
   for a,b in zip(ring.coords, list(ring.coords)[1:]):
    edge=LineString([a,b])
    if edge.length<.001:continue
    if any(abs(a[axis]-value)<.001 and abs(b[axis]-value)<.001 for axis,value in [(0,0),(0,2000),(1,0),(1,2000)]):tile_edges+=1;continue
    # Do not place a wall across the mouth of a mapped covered tunnel.
    if not tunnel_roof.is_empty and edge.difference(roof_margin).length<.001:portals+=1;continue
    ah,bh=bottom(*a),bottom(*b)
    if min(ah,bh)>GROUND-.001:continue
    topa=[a[0],GROUND,a[1]];topb=[b[0],GROUND,b[1]];lowa=[a[0],ah,a[1]];lowb=[b[0],bh,b[1]]
    walls.extend([*topa,*lowa,*topb,*topb,*lowa,*lowb])
 data['terrainWalls']=[pack({'positions':walls,'color':'#b9b9a9'})] if walls else []
 rebuilt=unary_union([geometry(r) for r in data['terrainSurface']]);water=unary_union([geometry(s['rings']) for s in data['surfaces'] if s['kind']=='water'])
 report={'id':data['id'],'cut_area_m2':cuts.area,'ground_area_m2':ground.area,'wall_triangles':len(walls)//9,'portal_boundary_segments_left_open':portals,'tile_boundary_segments_without_walls':tile_edges,'cut_water_overlap_m2':floating(cuts).intersection(floating(water)).area,'cut_beyond_negative_road_tolerance_m2':missing_area(cuts,depressed),'source_tunnel_roof_cut_area_m2':floating(cuts).intersection(floating(tunnel_roof).buffer(-.002)).area,'ground_reconstruction_difference_beyond_2mm_m2':missing_area(ground,rebuilt)+missing_area(rebuilt,ground),'inference':'Open approach cuts and retaining walls follow inferred negative road surfaces. Covered tunnel extent comes from source ways with flat portal caps; width/height may be inferred. Not a surveyed civil structure.'}
 return data,report

def main():
 R=Path(__file__).resolve().parents[2];CONFIG=profile_settings();D=CONFIG['experiment']/'constrained';O=D.parent/'terrain-pilot';O.mkdir(exist_ok=True);ids=sys.argv[1:] or ['utm44-211-723'];manifest=json.load(open(D/'manifest.json'));ids=[s['id'] for s in manifest['sectors']] if ids==['--all'] else ids;roads=pickle.loads((D.parent/'constrained-profile-cache.pkl').read_bytes())['roads'];roofs=[]
 for road in roads:
  if road['tags'].get('tunnel') not in [None,'no','building_passage']:roofs.append(road['centerline'].buffer(road['width']/2,cap_style=2,join_style=1,quad_segs=3))
 roof=unary_union(roofs);reports=[]
 for id in ids:
  data=json.load(open(D/(id+'.json')));ox,oy=data['origin'];local=transform(lambda x,y:(x-ox,oy-y),roof).intersection(unary_union([geometry(r) for r in data['coverage']]).buffer(50));data,report=prepare(data,local);(O/(id+'.json')).write_text(json.dumps(data,separators=(',',':')));reports.append(report);print(json.dumps(report),flush=True)
 manifest['sectors']=[s for s in manifest['sectors'] if s['id'] in ids]
 for s in manifest['sectors']:s['bytes']=(O/(s['id']+'.json')).stat().st_size;s.pop('compressedBytes',None)
 (O/'manifest.json').write_text(json.dumps(manifest,separators=(',',':')));(CONFIG['validation']/'terrain-approach-pilot.json').write_text(json.dumps({'status':'isolated; rendering and portal checks pending','sectors':len(reports),'affected_sectors':sum(r['cut_area_m2']>0 for r in reports),'reports':reports},indent=2))
if __name__=='__main__':main()
