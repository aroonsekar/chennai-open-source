"""Isolated pilot for source-way bridge approach ribbons. Acceptance is measured.
Never replaces public/world. Run with a sector ID, default Anna Flyover sector.
"""
import json,sys,time,math,hashlib,pickle,os
from pathlib import Path
from collections import defaultdict
import numpy as np
from shapely.geometry import shape,box,Polygon,Point
from shapely.ops import transform,unary_union
from shapely.strtree import STRtree
from shapely import constrained_delaunay_triangles,union_all
from pyproj import Transformer
from ribbon_profiles import width,solve
from ribbon_geometry import ribbon,polygons,generation_signature
from elevation import nominal_height
from derived_layers import source_fields
from junction_geometry import connected_patches
from pipeline_scope import profile_settings
R=Path(__file__).resolve().parents[2];CONFIG=profile_settings();O=CONFIG['output'];E=CONFIG['experiment'];E.mkdir(parents=True,exist_ok=True);V=CONFIG['validation'];P=Transformer.from_crs(4326,32644,always_xy=True);I=Transformer.from_crs(32644,4326,always_xy=True);started=time.time();sector_id=sys.argv[1] if len(sys.argv)>1 else 'utm44-209-721';manifest=json.load(open(O/'manifest.json'));s=next(s for s in manifest['sectors'] if s['id']==sector_id);tile=box(*s['bounds']).intersection(CONFIG['scope']);roads=[]
cache_key=hashlib.sha256((CONFIG['source']/'roads.geojson').read_bytes()+(R/'scripts/geo/ribbon_profiles.py').read_bytes()+(R/'scripts/geo/parameters.py').read_bytes()+(R/'scripts/geo/junction_geometry.py').read_bytes()).hexdigest()
cache_file=E/('constrained-profile-cache.pkl' if os.environ.get('RIBBON_CONSTRAINED')=='1' else 'profile-cache.pkl')
if os.environ.get('RIBBON_CONSTRAINED')=='1':
 E=E/'constrained';E.mkdir(exist_ok=True)
cache=pickle.loads(cache_file.read_bytes()) if cache_file.exists() else None
if os.environ.get('RIBBON_CONSTRAINED')=='1' and (not cache or cache['key']!=cache_key):raise RuntimeError('Rebuild the base profiles and constrained solver after source or algorithm changes')
if os.environ.get('RIBBON_CONSTRAINED')=='1':
 current_solver=json.load(open(V/'ribbon-constrained-solver.json'))
 if not current_solver.get('solver_success') or cache['report']!=current_solver:raise RuntimeError('No current feasible constrained profile; the previous cache is preserved but must not be promoted')
if cache and cache['key']==cache_key:
 roads,profile_report=cache['roads'],cache['report']
else:
 for f in json.load(open(CONFIG['source']/'roads.geojson'))['features']:
  g=transform(P.transform,shape(f['geometry']))
  if g.length<.000001:continue
  tags=f['properties'];w=width(tags);roads.append({'xy':list(g.coords),'tags':tags,'width':w,'buffer':g.buffer(w/2,cap_style=1,join_style=1,quad_segs=3)})
 profile_report=solve(roads)
 cache_file.write_bytes(pickle.dumps({'key':cache_key,'roads':roads,'report':profile_report}))
print('profile',json.dumps(profile_report),flush=True)
selected=[road for road in roads if road['buffer'].intersects(tile)];affected=[r for r in selected if any(abs(h)>.0001 for h in r['heights'])];unaffected=[r for r in selected if not any(abs(h)>.0001 for h in r['heights'])];print('pilot ways',len(selected),'affected',len(affected),flush=True)
all_faces=[];per_way=[];intra_jump=0;intra_bad=[];face_way=[];node_sets=[]
def plane(tri):
 a,b,c=tri;dx=b[0]-a[0];dy=b[1]-a[1];ex=c[0]-a[0];ey=c[1]-a[1];det=dx*ey-dy*ex
 if abs(det)<1e-10:return None
 return a,((b[2]-a[2])*ey-(c[2]-a[2])*dy)/det,(dx*(c[2]-a[2])-ex*(b[2]-a[2]))/det
def height(p,x,y):return p[0][2]+p[1]*(x-p[0][0])+p[2]*(y-p[0][1])
def points_of(g):
 if g.geom_type=='Point':return [(g.x,g.y)]
 if g.geom_type in ['LineString','LinearRing']:return list(g.coords)
 if g.geom_type=='Polygon':return list(g.exterior.coords)
 return [p for item in getattr(g,'geoms',[]) for p in points_of(item)]
for index,road in enumerate(affected):
 faces,metrics=ribbon(road);local=[];local_types=[]
 for face_index,tri in enumerate(faces):
  pl=plane(tri)
  if pl is None:continue
  cut=Polygon([(p[0],p[1]) for p in tri]).intersection(tile)
  for poly in polygons(cut):
   if poly.area<1e-8:continue
   for face in constrained_delaunay_triangles(poly).geoms:
    local.append([(x,y,height(pl,x,y)) for x,y in list(face.exterior.coords)[:3]]);local_types.append('ribbon' if face_index<metrics['ribbon_face_count'] else 'cap')
 # Compare touching/overlapping triangles of each way. This catches cap/ribbon
 # discontinuities that slope-only or source-node tests cannot detect.
 geoms=[Polygon([(x,y) for x,y,h in tri]) for tri in local];planes=[plane(t) for t in local];tree=STRtree(geoms);jump=0;worst=None
 for i,g in enumerate(geoms):
  for j in tree.query(g,predicate='intersects'):
   j=int(j)
   if j<=i or planes[i] is None or planes[j] is None:continue
   overlap=g.intersection(geoms[j]);coords=points_of(overlap)
   if coords:
    x,y=max(coords,key=lambda p:abs(height(planes[i],*p)-height(planes[j],*p)));difference=abs(height(planes[i],x,y)-height(planes[j],x,y))
    if difference>jump:jump=difference;worst={'types':[local_types[i],local_types[j]],'xy':[x,y],'heights':[height(planes[i],x,y),height(planes[j],x,y)],'overlap_kind':overlap.geom_type,'overlap_area_m2':overlap.area,'triangles':[local[i],local[j]]}
 intra_jump=max(intra_jump,jump)
 if jump>.01:intra_bad.append({'id':road['tags']['osm_id'],'max_height_jump_m':jump,'worst':worst})
 per_way.append({'id':road['tags']['osm_id'],'triangles':len(local),'max_intra_way_jump_m':jump,**metrics});all_faces.extend(local);face_way.extend([index]*len(local));node_sets.append(set(road['tags']['nodes']))
 if index%40==0:print('ribbons',index,'faces',len(all_faces),'max jump',intra_jump,flush=True)
# Junction continuity uses source-shared nodes, never arbitrary geometric crossings.
geoms=[Polygon([(x,y) for x,y,h in tri]) for tri in all_faces];planes=[plane(t) for t in all_faces];tree=STRtree(geoms);junction_jump=0;junction_bad={};junction_details={};shared_pairs={};junction_regions={};separate_crossings=0;separate_max_jump=0
for i,g in enumerate(geoms):
 for j in tree.query(g,predicate='intersects'):
  j=int(j);a=face_way[i];b=face_way[j]
  if j<=i or a==b or planes[i] is None or planes[j] is None:continue
  key=tuple(sorted((a,b)))
  if key not in shared_pairs:shared_pairs[key]=node_sets[a]&node_sets[b]
  if not shared_pairs[key]:continue
  overlap=g.intersection(geoms[j])
  if key not in junction_regions:junction_regions[key]=unary_union([patch for patch,nodes in connected_patches(affected[a],affected[b])])
  region=junction_regions[key]
  if not region.intersects(overlap):
   coords=points_of(overlap)
   if coords:separate_crossings+=1;separate_max_jump=max(separate_max_jump,max(abs(height(planes[i],x,y)-height(planes[j],x,y)) for x,y in coords))
   continue
  coords=points_of(overlap.intersection(region))
  if not coords:continue
  difference=max(abs(height(planes[i],x,y)-height(planes[j],x,y)) for x,y in coords);junction_jump=max(junction_jump,difference)
  if difference>.01:
   ids=(affected[a]['tags']['osm_id'],affected[b]['tags']['osm_id'])
   if difference>junction_bad.get(str(ids),0):
    junction_bad[str(ids)]=difference
    x,y=max(coords,key=lambda p:abs(height(planes[i],*p)-height(planes[j],*p)))
    nodes=[p for n,p in zip(affected[a]['tags']['nodes'],affected[a]['xy']) if n in shared_pairs[key]]
    junction_details[str(ids)]={'xy':[x,y],'nearest_shared_node_m':min(math.dist((x,y),p) for p in nodes),'heights':[height(planes[i],x,y),height(planes[j],x,y)],'overlap_area_m2':g.intersection(geoms[j]).area}
flat=unary_union([r['buffer'].intersection(tile) for r in unaffected]);flat_faces=[]
for poly in polygons(flat):
 for face in constrained_delaunay_triangles(poly).geoms:flat_faces.append([(x,y,0) for x,y in list(face.exterior.coords)[:3]])
# Keep a precise triangle layer separate from the accepted flat-reference surfaces.
data=source_fields(json.load(open(O/(sector_id+'.json'))));ox,oy=data['origin'];positions=[];actual=[];max_slope=0;steep=0
for tri in [*flat_faces,*all_faces]:
 xyz=[(round(x-ox,3),round(h+.12,4),round(oy-y,3)) for x,y,h in tri];positions.extend(v for point in xyz for v in point);poly=Polygon([(x,z) for x,h,z in xyz])
 if poly.area>1e-8:actual.append(poly)
 a,b,c=xyz;u=np.array(b)-a;v=np.array(c)-a;normal=np.cross(u,v);area=abs(normal[1])/2
 if area>.01:
  slope=math.hypot(normal[0],normal[2])/abs(normal[1]);max_slope=max(max_slope,slope);steep+=int(slope>.10001)
source=transform(lambda x,y:(x-ox,oy-y),unary_union([r['buffer'].intersection(tile) for r in selected]));built=union_all(actual,grid_size=.001);deviation=source.hausdorff_distance(built);missing=source.difference(built.buffer(.002)).area;outside=built.difference(source.buffer(.002)).area
(E/(sector_id+'-footprints.wkt')).write_text(source.wkt+'\n'+built.wkt)
source_parts=polygons(source);built_parts=polygons(built)
slivers=[Polygon(h) for p in built_parts for h in p.interiors if Polygon(h).area<.1 and source.covers(Polygon(h).representative_point())]
external_deviation=unary_union([p.exterior for p in source_parts]).hausdorff_distance(unary_union([p.exterior for p in built_parts]))
data['roadMesh']=[{'positions':positions,'color':'#858b85'}];(E/(sector_id+'.json')).write_text(json.dumps(data,separators=(',',':')))
s=dict(s);s.pop('compressedBytes',None);s['bytes']=(E/(sector_id+'.json')).stat().st_size;manifest['sectors']=[s];manifest['default']=list(I.transform((s['bounds'][0]+s['bounds'][2])/2,(s['bounds'][1]+s['bounds'][3])/2));
if os.environ.get('RIBBON_BATCH')!='1':(E/'manifest.json').write_text(json.dumps(manifest,separators=(',',':')))

report={'generation_signature':generation_signature(cache_file),'status':'experimental; not accepted','sector':sector_id,'source_profile':profile_report,'pilot_source_ways':len(selected),'affected_ways':len(affected),'triangles':len(positions)//9,'max_triangle_slope':max_slope,'triangles_over_10_percent':steep,'max_intra_way_height_jump_m':intra_jump,'intra_way_failures':intra_bad,'max_shared_node_way_overlap_height_jump_m':junction_jump,'shared_node_way_failures':junction_bad,'non_junction_overlap_triangle_pairs_with_shared_way_ids':separate_crossings,'non_junction_overlap_max_height_difference_m':separate_max_jump,'shared_node_way_details':junction_details,'xy_hausdorff_m':deviation,'external_boundary_hausdorff_m':external_deviation,'introduced_sub_tolerance_holes':len(slivers),'introduced_sub_tolerance_hole_area_m2':sum(p.area for p in slivers),'missing_xy_area_beyond_2mm_m2':missing,'outside_xy_area_beyond_2mm_m2':outside,'processing_seconds':time.time()-started,'ways':per_way,'footprint_measurement_grid_m':.001,'note':'Isolated topology/profile experiment. Absolute elevations and approach geometry are inferred. Cross-sector seams and all shared/nonshared road-overlap cases still require review.'}
import pickle
(E/(sector_id+'-report.pkl')).write_bytes(pickle.dumps(report))
(V/('ribbon-constrained-'+sector_id+'.json' if os.environ.get('RIBBON_CONSTRAINED')=='1' else 'ribbon-pilot.json')).write_text(json.dumps(report,indent=2));(E/(sector_id+'-report.json')).write_text(json.dumps(report,indent=2));print(json.dumps({k:v for k,v in report.items() if k not in ['ways','intra_way_failures','shared_node_way_failures']},indent=2));print('jump failures',len(intra_bad),len(junction_bad));
