"""Source-bounded Senate House silhouette study, explicitly inferred architecture.
No public-sector/source payload is changed. The coarse OSM rectangle is retained.
"""
import json,math,xml.etree.ElementTree as ET
from pathlib import Path
import numpy as np
from shapely.geometry import Polygon,Point,box
from shapely import constrained_delaunay_triangles
from shapely.ops import transform,unary_union
from pyproj import Transformer
from geometry_metrics import missing_area
R=Path(__file__).resolve().parents[2];D=json.load(open(R/'public/world/utm44-211-722.json'));b=next(b for b in D['buildings'] if b['id']=='w23894473');ring=b['rings'][0];p=Polygon(ring)
origin=np.array(ring[0]);u=np.array(ring[1])-origin;v=np.array(ring[3])-origin;W=float(np.linalg.norm(u));L=float(np.linalg.norm(v));u/=W;v/=L
# Actual OSM edges define both axes. Never align this building to screen/world axes.
def xy(x,z):return tuple(origin+u*x+v*z)
def poly(points):return Polygon([xy(x,z) for x,z in points]).intersection(p)
def rect(x0,z0,x1,z1):return poly([(x0,z0),(x1,z0),(x1,z1),(x0,z1)])
def rings(g):return [[[round(x,6),round(z,6)] for x,z in r.coords] for r in [g.exterior,*g.interiors]]
parts=[]
def part(g,lo,hi,color):
 for q in ([g] if g.geom_type=='Polygon' else list(g.geoms)):
  if q.area>1e-8:parts.append({'rings':rings(q),'bottom':lo,'top':hi,'color':color})
red='#af6d57';cream='#e8d5b4';dark='#465452';roof='#bd866b';part(p,0,.7,'#bca58a')
# Approximate end blocks and central hall fit wholly inside the source outline.
for a,c in [(.12,22),(L-22,L-.12)]:
 q=rect(.12,a,W-.12,c);part(q,.7,17.8,red);part(q,17.8,18.3,cream);part(q,18.3,18.9,red)
part(rect(4.8,22,W-4.8,L-22),.7,20.7,red);part(rect(4.7,22,W-4.7,L-22),20.7,21.2,cream)
part(rect(.12,22,W-.12,L-22),.7,10.5,red);part(rect(.08,22,W-.08,L-22),10.5,11,cream)
# Window reliefs lie within the source boundary, outside the inset body faces.
def plane(points,map_point,color):
 shape=Polygon(points);tris=[]
 for t in constrained_delaunay_triangles(shape).geoms:
  tris.extend([map_point(x,y) for x,y in list(t.exterior.coords)[:3]])
 parts.append({'rings':b['rings'],'bottom':0,'top':1,'color':color,'triangles':tris})
def arch(center,base,width,height,map_point):
 def outline(w,h,bottom):
  radius=w/2;spring=bottom+h-radius
  return [(center-radius,bottom),(center+radius,bottom)]+[(center+radius*math.cos(math.pi*j/10),spring+radius*math.sin(math.pi*j/10)) for j in range(11)]
 plane(outline(width,height,base),map_point,cream)
 # Inner infill is slightly farther out than the cream border, still in bounds.
 plane(outline(width-.5,height-.4,base+.15),lambda a,y:map_point(a,y,True),dark)
def wall(axis,constant,outward):
 def f(a,y,inner=False):
  offset=(.025 if inner else 0)*outward
  x,z=xy(constant+offset,a) if axis=='u' else xy(a,constant+offset)
  return [x,z,y]
 return f
for zface,outward in [(.06,-1),(L-.06,1)]:
 f=wall('v',zface,outward)
 for x,w,h in [(W*.24,5.5,8),(W*.5,7,10),(W*.76,5.5,8)]:arch(x,7.1,w,h,f)
 for x in np.linspace(4,W-4,5):arch(float(x),1.2,2.4,4.8,f)
for xface,outward in [(.06,-1),(W-.06,1)]:
 f=wall('u',xface,outward)
 for z in [7,15,L-15,L-7]:arch(z,7.5,4.6,8.2,f)
 for z in np.linspace(26,L-26,8):arch(float(z),1.3,3.1,7.8,f)
# Circular clerestory infill and restrained pale trim are visual inference.
for xface,outward in [(4.74,-1),(W-4.74,1)]:
 f=wall('u',xface,outward)
 for z in np.linspace(30,L-30,6):
  for radius,color,inner in [(1.35,cream,False),(1.05,dark,True)]:
   plane([(float(z)+radius*math.cos(a),16.4+radius*math.sin(a)) for a in np.linspace(0,2*math.pi,17)[:-1]],lambda a,y:f(a,y,inner),color)
# Four major square shafts and faceted domes; all dimensions are inference.
def dome(cx,cz,r,base,rise,color):
 triangles=[];segments=12;bands=5
 def point(a,b):
  x,z=xy(cx+r*math.cos(b)*math.cos(a),cz+r*math.cos(b)*math.sin(a));return [x,z,base+rise*math.sin(b)]
 for j in range(bands):
  b0=j/bands*math.pi/2;b1=(j+1)/bands*math.pi/2
  for i in range(segments):
   a0=i/segments*2*math.pi;a1=(i+1)/segments*2*math.pi
   triangles.extend([point(a0,b0),point(a0,b1),point(a1,b0)])
   if j<bands-1:triangles.extend([point(a1,b0),point(a0,b1),point(a1,b1)])
 parts.append({'rings':b['rings'],'bottom':base,'top':base+rise,'color':color,'triangles':triangles})
for cx in [4.1,W-4.1]:
 for cz in [25,L-25]:
  q=rect(cx-3.6,cz-3.6,cx+3.6,cz+3.6);part(q,10.5,24.5,red);part(q,24.5,25,cream)
  dome(cx,cz,3.55,25,4.7,roof)
  band=poly([(cx+3.5*math.cos(i*math.pi/6),cz+3.5*math.sin(i*math.pi/6)) for i in range(12)]);part(band,25,25.35,cream)
  part(poly([(cx+.22*math.cos(i*math.pi/3),cz+.22*math.sin(i*math.pi/3)) for i in range(6)]),29.5,31,'#cbb184')
  for side,outward in [(cx-3.64,-1),(cx+3.64,1)]:arch(cz,18.8,4.5,5.6,wall('u',side,outward))
  for side,outward in [(cz-3.64,-1),(cz+3.64,1)]:arch(cx,18.8,4.5,5.6,wall('v',side,outward))
for cx in [2,W-2]:
 for cz in [2.1,L-2.1]:
  q=poly([(cx+1.25*math.cos(i*math.pi/4),cz+1.25*math.sin(i*math.pi/4)) for i in range(8)]);part(q,18.7,22,red);dome(cx,cz,1.25,22,1.6,cream)
for item in parts:
 if "triangles" in item:item["triangles"]=[[round(v,3) for v in point] for point in item["triangles"]]
# Audit *all* actual triangle XY vertices, including reliefs/domelike surfaces.
outside=0
for item in parts:
 for x,z,*_ in item.get('triangles',[]):outside=max(outside,p.distance(Point(x,z)))
assert outside<.002,outside
P=Transformer.from_crs(4326,32644,always_xy=True);I=Transformer.from_crs(32644,4326,always_xy=True);ox,oy=D['origin'];lonlat=I.transform(ox+p.centroid.x,oy-p.centroid.y)
current=ET.parse(R/'data/chennai/references/metadata/senate-current.osm').getroot();nodes={n.get('id'):P.transform(float(n.get('lon')),float(n.get('lat'))) for n in current.findall('node')};way=current.find("way[@id='23894473']");current_poly=Polygon([(nodes[n.get('ref')][0]-ox,oy-nodes[n.get('ref')][1]) for n in way.findall('nd')])
# Lossless per-part index transport. The renderer expands before normal creation.
transport_before=sum(len(q.get('triangles',[])) for q in parts)
for item in parts:
 if 'triangles' not in item:continue
 seen={};vertices=[];indices=[]
 for point in item['triangles']:
  key=tuple(point)
  if key not in seen:seen[key]=len(vertices);vertices.append(point)
  indices.append(seen[key])
 item['triangles']=vertices;item['indices']=indices
transport_after=sum(len(q.get('triangles',[])) for q in parts)
model={'source_id' :b['id'],'origin':D['origin'],'source_rings':b['rings'],'width':W,'length':L,'axes':[u.tolist(),v.tolist()],'landmark':{'id':b['id'],'name':'Senate House','display_name':'Senate House · silhouette study','xy':[ox+p.centroid.x,oy-p.centroid.y],'lonlat':list(lonlat),'featured':True,'inside_generated_core':True,'footprint_id':b['id'],'geometry_role':'OSM building rectangle, coarse footprint','model_status':'inferred hall, domes and arched-window silhouette; not surveyed'},'study':{'id':b['id'],'name':'Senate House silhouette study','height_source':'inferred heights and subdivisions; no surveyed dimensions','parts':parts}}
(R/'src/world/landmarks/senate-data.ts').write_text('// Generated by scripts/geo/senate_study.py; © OpenStreetMap contributors, ODbL. Architecture explicitly inferred.\nexport const senateData = '+json.dumps(model,separators=(',',':'))+';\n')
report={'status':'generated source-bounded study; actual results in senate-house/metrics.json and browser/senate-report.json','source_id':b['id'],'sector':D['id'],'source_area_m2':p.area,'source_width_m':W,'source_length_m':L,'source_axis_bearing_degrees':math.degrees(math.atan2(u[0],-u[1]))%360,'current_reference_deviation_m':current_poly.hausdorff_distance(p),'maximum_generated_vertex_outside_m':outside,'parts':len(parts),'triangle_vertices_before_indexing':transport_before,'triangle_vertices_after_indexing':transport_after,'inferred_height_m':31,'limitations':'OSM is a coarse four-corner rectangle. Actual architectural projection, tower centres, heights, hall partitions, windows and roof details are inferred. All use source axes and stay within the source rectangle; no claim of complete architectural/survey verification.'}
(R/'data/chennai/validation/senate-study.json').write_text(json.dumps(report,indent=2));print(json.dumps(report,indent=2))
