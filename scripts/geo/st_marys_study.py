"""Footprint-bounded St Mary's Church study. All vertical dimensions are inferred."""
import json, math, hashlib, xml.etree.ElementTree as ET
from pathlib import Path
import numpy as np
from shapely.geometry import Polygon, Point
from shapely import constrained_delaunay_triangles
from pyproj import Transformer
R=Path(__file__).resolve().parents[2]
D=json.load(open(R/'public/world/utm44-211-722.json'))
b=next(b for b in D['buildings'] if b['id']=='w28746263'); ring=b['rings'][0]; footprint=Polygon(ring)
# Ring indices are guarded verbatim in the runtime. Axes follow the mapped nave.
o=np.array(ring[4]);u=np.array(ring[5])-o;L=float(np.linalg.norm(u));u/=L
v=np.array([-u[1],u[0]])
def xy(x,z):return tuple(o+u*x+v*z)
def local(p):d=np.array(p)-o;return np.array([d@u,d@v])
def poly(points):return Polygon([xy(x,z) for x,z in points]).intersection(footprint)
def rect(x0,z0,x1,z1):return poly([(x0,z0),(x1,z0),(x1,z1),(x0,z1)])
def rings(p):return [[[round(x,6),round(z,6)] for x,z in r.coords] for r in [p.exterior,*p.interiors]]
parts=[]
def solid(p,lo,hi,color):
 p=p.intersection(footprint)
 if p.is_empty:return
 for q in ([p] if p.geom_type=='Polygon' else p.geoms):
  if q.area>1e-8:parts.append(dict(rings=rings(q),bottom=lo,top=hi,color=color))
def triangles(vertices,color):
 parts.append(dict(rings=b['rings'],bottom=0,top=1,color=color,triangles=[[round(float(x),4),round(float(z),4),round(float(y),4)] for x,z,y in vertices]))
cream='#eee4cd';trim='#f6efdf';stone='#c2b9a5';dark='#394b45';roof='#d9d7c4'
solid(footprint,0,.45,stone)
body=Polygon([ring[i] for i in [4,5,10,11]])
tower=Polygon([ring[i] for i in [0,1,14,15]])
east=Polygon([ring[i] for i in [6,7,8,9]])
# Entire mapped connector remains present; its roofing/height is illustrative.
solid(footprint.buffer(-.08),.45,4.8,cream)
solid(body.buffer(-.12),.45,6.6,cream)
solid(east.buffer(-.1),.45,6.1,cream)
W=float(np.mean([local(ring[i])[1] for i in [10,11]]))
# Three longitudinal barrel roofs express published nave/aisle construction.
# Every strip is clipped to the mapped nave, not scaled to historical interior dimensions.
for a,c,rise in [(0,W*.28,1.05),(W*.28,W*.72,2.15),(W*.72,W,1.05)]:
 n=12
 for j in range(n):
  z0=a+(c-a)*j/n;z1=a+(c-a)*(j+1)/n
  q=rect(0,z0,L,z1).intersection(body.buffer(-.14))
  if q.is_empty:continue
  height=lambda z:6.6+rise*math.sqrt(max(0,1-((z-(a+c)/2)/((c-a)/2))**2))
  for t in constrained_delaunay_triangles(q).geoms:
   points=list(t.exterior.coords)[:3]
   # +Y-facing winding in world X/Y/Z.
   if Polygon(points).exterior.is_ccw:points.reverse()
   triangles([[x,z,height(local([x,z])[1])] for x,z in points],roof)
# Pale nave cornices retained within the footprint.
solid(body.buffer(-.015).difference(body.buffer(-.3)),6.25,6.8,trim)
solid(east.buffer(-.015).difference(east.buffer(-.25)),5.9,6.4,trim)
# Source-defined western tower; stepped inset keeps every moulding in bounds.
solid(tower.buffer(-.23),.45,16.6,cream)
for lo,hi,inset in [(4.7,5.05,.05),(15.9,16.5,.04),(20.6,21.1,.08)]:solid(tower.buffer(-inset),lo,hi,trim)
solid(tower.buffer(-.4),16.5,20.7,cream)
tc=local([tower.centroid.x,tower.centroid.y]);tcx,tcz=tc
radius=min(tower.centroid.distance(tower.exterior)-.45,3.5)
def regular(r,n=8):return poly([(tcx+r*math.cos(a),tcz+r*math.sin(a)) for a in np.linspace(0,2*math.pi,n,endpoint=False)])
solid(regular(radius),21,22.8,cream);solid(regular(radius+.12),22.65,23,trim)
# Eight faceted sides, tall white spire, ball and cross observed in the PD photo.
verts=[]
for i in range(8):
 a=i*math.pi/4;c=(i+1)*math.pi/4
 p0=xy(tcx+2.2*math.cos(a),tcz+2.2*math.sin(a));p1=xy(tcx+2.2*math.cos(c),tcz+2.2*math.sin(c));tip=xy(tcx,tcz)
 verts.extend([[*p1,23],[*p0,23],[*tip,30]])
triangles(verts,trim)
solid(regular(.28),29.9,30.45,dark)
solid(rect(tcx-.08,tcz-.08,tcx+.08,tcz+.08),30.4,31.8,dark)
solid(rect(tcx-.65,tcz-.08,tcx+.65,tcz+.08),31.15,31.31,dark)
# Arched reliefs on all tower faces, clipped inward. Not invented footprint extensions.
def plane(points,mapper,color,normal):
 out=[]
 for t in constrained_delaunay_triangles(Polygon(points)).geoms:
  a=[mapper(x,y) for x,y in list(t.exterior.coords)[:3]]
  xyz=[np.array([p[0],p[2],p[1]]) for p in a]
  if np.dot(np.cross(xyz[1]-xyz[0],xyz[2]-xyz[0]),normal)<0:a.reverse()
  out.extend(a)
 triangles(out,color)
def arch(center,base,width,height,mapper,normal):
 def outline(w,h,y):
  rad=w/2;spring=y+h-rad
  return [(center-rad,y),(center+rad,y)]+[(center+rad*math.cos(j*math.pi/12),spring+rad*math.sin(j*math.pi/12)) for j in range(13)]
 plane(outline(width,height,base),lambda a,y:mapper(a,y,0),stone,normal)
 plane(outline(width-.35,height-.3,base+.12),lambda a,y:mapper(a,y,.025),dark,normal)
 # restrained horizontal louvres remain inside the lower rectangular opening
 for y in np.arange(base+.5,base+height-width*.5,.38):
  plane([(center-width*.32,y),(center+width*.32,y),(center+width*.32,y+.09),(center-width*.32,y+.09)],lambda a,y:mapper(a,y,.04),cream,normal)
# Work with each actual tower edge, no assumed cardinal alignment.
tr=list(tower.exterior.coords)[:-1]
if not tower.exterior.is_ccw:tr.reverse()
for i,p0 in enumerate(tr):
 p1=tr[(i+1)%len(tr)];start=np.array(p0);direction=np.array(p1)-start;length=float(np.linalg.norm(direction));direction/=length
 outward=np.array([direction[1],-direction[0]])
 def mapper(a,y,offset,base=start,d=direction,n=outward):
  q=base+d*a-n*(.2-offset);return [q[0],q[1],y]
 normal=[outward[0],0,outward[1]]
 arch(length/2,5.2,2.2,4.8,mapper,normal)
 # upper belfry face has a deeper inset
 def upper(a,y,offset,base=start,d=direction,n=outward):
  q=base+d*a-n*(.37-offset);return [q[0],q[1],y]
 arch(length/2,17.1,2.7,3.1,upper,normal)
 # Pale belfry pilasters visible in the reference photo; inferred dimensions.
 for a in [length*.16,length*.30,length*.70,length*.84]:
  plane([(a-.13,16.8),(a+.13,16.8),(a+.13,20.55),(a-.13,20.55)],lambda a,y:upper(a,y,.05),trim,normal)
 # Triangular pediment reads above the belfry, stays inside its own tower edge.
 plane([(length*.18,20.7),(length*.82,20.7),(length*.5,22.15)],lambda a,y:mapper(a,y,0),trim,normal)
# Circular oculi on the octagonal collar, observed in the unscaled photograph.
for i in range(8):
 a=(i+.5)*math.pi/4;normal=np.array([math.cos(a),math.sin(a)]);tangent=np.array([-normal[1],normal[0]])
 center=np.array([tcx,tcz])+normal*(radius*math.cos(math.pi/8)+.012)
 outward=u*normal[0]+v*normal[1]
 for r,col,offset in [(.48,stone,0),(.32,dark,.018)]:
  def mapper(q,y,center=center,tangent=tangent,normal=normal,offset=offset):
   point=center+tangent*q+normal*offset; x,z=xy(*point);return [x,z,y]
  plane([(r*math.cos(t),21.85+r*math.sin(t)) for t in np.linspace(0,2*math.pi,17,endpoint=False)],mapper,col,[outward[0],0,outward[1]])
# Guard every rendered part, including projected triangle vertices.
outside=0
for p in parts:
 for x,z,*_ in p.get('triangles',[]):outside=max(outside,footprint.distance(Point(x,z)))
 for ring0 in p['rings']:
  for x,z in ring0:outside=max(outside,footprint.distance(Point(x,z)))
assert outside<.002,outside
# Batch equal-color triangle layers before transport; preserve every triangle.
before_batch=len(parts)
solid_parts=[p for p in parts if 'triangles' not in p]; batches={}
for p in parts:
 if 'triangles' not in p:continue
 if p['color'] not in batches:batches[p['color']]={**p,'triangles':[]}
 batches[p['color']]['triangles'].extend(p['triangles'])
parts=solid_parts+list(batches.values())
# Exact index transport, expanded by the common study renderer before normals.
for p in parts:
 if 'triangles' not in p:continue
 unique={};vertices=[];indices=[]
 for point in p['triangles']:
  key=tuple(point)
  if key not in unique:unique[key]=len(vertices);vertices.append(point)
  indices.append(unique[key])
 p['triangles']=vertices;p['indices']=indices
P=Transformer.from_crs(4326,32644,always_xy=True);I=Transformer.from_crs(32644,4326,always_xy=True);ox,oy=D['origin'];lonlat=I.transform(ox+footprint.centroid.x,oy-footprint.centroid.y)
# Earlier successful response is retained; a later 403 does not invalidate its bytes.
ref=R/'data/chennai/references/st-marys-fort/current.osm';meta=json.load(open(ref.with_name('source-reference.json')))
assert hashlib.sha256(ref.read_bytes()).hexdigest()==meta['sha256']
xml=ET.parse(ref).getroot();nodes={n.get('id'):P.transform(float(n.get('lon')),float(n.get('lat'))) for n in xml.findall('node')};way=xml.find("way[@id='28746263']")
current=Polygon([(nodes[n.get('ref')][0]-ox,oy-nodes[n.get('ref')][1]) for n in way.findall('nd')])
model=dict(source_id=b['id'],origin=D['origin'],source_rings=b['rings'],tower_center=list(tower.centroid.coords)[0],nave_center=list(body.centroid.coords)[0],landmark=dict(id=b['id'],name="St Mary's Church · Fort St George",display_name="St Mary's Church · architectural study",xy=[ox+footprint.centroid.x,oy-footprint.centroid.y],lonlat=list(lonlat),featured=True,inside_generated_core=True,footprint_id=b['id'],geometry_role='OSM building footprint',model_status='source-bounded west tower and barrel roofs; all heights and details inferred'),study=dict(id=b['id'],name="St Mary's Church architectural study",height_source='All heights inferred from unscaled public-domain photograph; no surveyed elevation',parts=parts))
(R/'src/world/landmarks/st-marys-data.ts').write_text('// Generated by scripts/geo/st_marys_study.py; © OpenStreetMap contributors, ODbL. All heights/details inferred.\nexport const stMarysData = '+json.dumps(model,separators=(',',':'))+';\n')
report=dict(source_id=b['id'],sector=D['id'],source_area_m2=footprint.area,source_axis_bearing_degrees=math.degrees(math.atan2(u[0],-u[1]))%360,current_api_acquired_utc=meta['acquired_utc'],current_api_source_deviation_m=current.hausdorff_distance(footprint),maximum_generated_vertex_outside_m=outside,inferred_height_m=31.8,parts=len(parts),parts_before_batching=before_batch,status='Generated study; rerun actual mesh/reference and browser checks after regeneration',limitations='Published west-tower/east-sanctuary orientation and rounded roof inform silhouette. All heights, roof subdivision, spire proportion and openings inferred; not survey or complete architectural acceptance.')
assert report['current_api_source_deviation_m']<.002
(R/'data/chennai/validation/st-marys-study.json').write_text(json.dumps(report,indent=2));print(json.dumps(report,indent=2))
