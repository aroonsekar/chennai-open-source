"""Stylised stadium tiers/canopies inside the exact mapped stand footprint.
All vertical dimensions and stand segmentation are artistic inferences.
"""
import json,math
from pathlib import Path
from shapely.geometry import Polygon,box,MultiPoint
from shapely import set_precision, delaunay_triangles, constrained_delaunay_triangles
from shapely.ops import unary_union
R=Path(__file__).resolve().parents[2];O=R/'public/world';V=R/'data/chennai/validation';manifest=json.load(open(O/'manifest.json'));reports=[]
def polys(g):
 if g.geom_type=='Polygon':return [g]
 return [p for c in getattr(g,'geoms',[]) for p in polys(c)]
def rings(g):return [[[round(x,3),round(z,3)] for x,z in r.coords] for r in [g.exterior,*g.interiors]]
for s in manifest['sectors']:
 file=O/(s['id']+'.json');d=json.load(open(file));targets=[b for b in d['buildings'] if b['id']=='r60961']
 if not targets:continue
 studies=[]
 for b in targets:
  p=set_precision(Polygon(b['rings'][0],b['rings'][1:]),.001)
  if len(p.interiors)!=1:raise ValueError('Stadium requires the mapped open field, not a guessed oval')
  field=Polygon(p.interiors[0]);cx,cz=field.centroid.coords[0];parts=[];rebuilt=[];last=field
  distances=[3,6,9,12,15,18,21,25,30,40,1000]
  for i,distance in enumerate(distances):
   expanded=set_precision(field.buffer(distance,quad_segs=4),.001);band=p.intersection(expanded.difference(last));last=expanded
   # Colour split is a visual inference from the oblique reference, not a stand survey.
   for zone,col in [(box(-10000,-10000,10000,cz-35),'#719baa'),(box(-10000,cz-35,10000,10000),'#d1b270')]:
    for poly in polys(set_precision(band.intersection(zone),.001)):
     if poly.area<.000001:continue
     rr=rings(poly);parts.append({'rings':rr,'bottom':0,'top':min(22,2+i*2),'color':col});rebuilt.append(Polygon(rr[0],rr[1:]))
  canopy=p.difference(field.buffer(12,quad_segs=4));count=24;half=math.pi/count
  for i in range(count):
   angle=2*math.pi*i/count;wedge=Polygon([(cx,cz),(cx+1000*math.cos(angle-half),cz+1000*math.sin(angle-half)),(cx+1000*math.cos(angle+half),cz+1000*math.sin(angle+half))])
   for poly in polys(set_precision(canopy.intersection(wedge),.001)):
    if poly.area<.000001:continue
    # Boundary-only Earcut can omit a tensile roof's interior peak. Seed a
    # constrained interior vertex, then clip every triangle back to source XY.
    peak=poly.representative_point();coordinates=list(poly.exterior.coords)[:-1]+[peak.coords[0]]
    coordinates += [point for ring in poly.interiors for point in list(ring.coords)[:-1]]
    triangles=[]
    for triangle in delaunay_triangles(MultiPoint(coordinates)).geoms:
     for piece in polys(triangle.intersection(poly)):
      if piece.area<.000001:continue
      for face in constrained_delaunay_triangles(piece).geoms:
       for x,z in list(face.exterior.coords)[:3]:
        raised=math.hypot(x-peak.x,z-peak.y)<.00001
        triangles.append([round(x,3),round(z,3),26.5 if raised else 24])
    parts.append({'rings':rings(poly),'bottom':24,'top':24,'color':'#f0eee0','triangles':triangles,'roof':{'center':[cx,cz],'angle':angle,'halfAngle':half,'rise':2.5}})
  actual=unary_union(rebuilt);deviation=p.hausdorff_distance(actual);missing=p.difference(actual.buffer(.002)).area;outside=actual.difference(p.buffer(.002)).area
  assert deviation<.002 and missing<.001 and outside<.001,(deviation,missing,outside)
  studies.append({'id':b['id'],'name':'Chepauk stand/canopy study','parts':parts,'height_source':'architectural-inference; no measured stand/canopy height'})
  reports.append({'id':b['id'],'sector':s['id'],'source_area_m2':p.area,'tier_union_area_m2':actual.area,'hausdorff_m':deviation,'missing_area_beyond_2mm_m2':missing,'outside_area_beyond_2mm_m2':outside,'source_holes':len(p.interiors),'study_parts':len(parts),'canopy_peak_vertices':sum(sum(v[2]>26 for v in part.get('triangles',[])) for part in parts),'inferred':'tier heights 2–22 m, canopy 24–26.5 m, stand segmentation and colours; no floodlight locations invented','source_reference':'2023-03-22 Commons photograph; source OSM r60961 stand outline with open-field hole'})
 d['landmarkStudies']=[x for x in d.get('landmarkStudies',[]) if x['id']!='r60961']+studies;raw=json.dumps(d,separators=(',',':'));file.write_text(raw);s['bytes']=len(raw.encode())
(O/'manifest.json').write_text(json.dumps(manifest,separators=(',',':')));(V/'stadium-study.json').write_text(json.dumps({'status':'architectural study; browser/recognition review pending','reports':reports},indent=2));print(json.dumps(reports,indent=2))
