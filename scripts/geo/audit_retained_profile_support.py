"""Resolve conservative whole-way profile flags using actual ribbon surfaces.
Compare old/new XYZ planes over every clipped face overlap outside candidate
cells, and separately reject newly acquired road widths entering retained land.
"""
import json,pickle,hashlib,time
import numpy as np
from shapely.geometry import shape,box,Polygon
from shapely.ops import unary_union
from shapely.strtree import STRtree
from pipeline_scope import ROOT,profile_settings
from profile_archive import accepted_profiles
from ribbon_geometry import ribbon,polygons

def plane(tri):
 a,b,c=tri;dx,dy=b[0]-a[0],b[1]-a[1];ex,ey=c[0]-a[0],c[1]-a[1];det=dx*ey-dy*ex
 if abs(det)<1e-10:return None
 return a,((b[2]-a[2])*ey-(c[2]-a[2])*dy)/det,(dx*(c[2]-a[2])-ex*(b[2]-a[2]))/det

def points(g):
 if g.geom_type=='Point':return [(g.x,g.y)]
 if g.geom_type in ['LineString','LinearRing']:return list(g.coords)
 if g.geom_type=='Polygon':return list(g.exterior.coords)
 return [p for item in getattr(g,'geoms',[]) for p in points(item)]

def main():
 start=time.monotonic();config=profile_settings();assert config['candidate'];base,path=accepted_profiles(ROOT);old={r['tags']['osm_id']:r for r in base['roads']};new=pickle.loads((config['experiment']/'constrained-profile-cache.pkl').read_bytes())
 selected=unary_union([box(*s['bounds']) for s in json.loads((config['output']/'manifest.json').read_text())['sectors']]);retained=shape(json.loads((ROOT/'data/chennai/master/runtime-scope.json').read_text())['geometry']).difference(selected)
 delta=json.loads((config['validation']/'core-profile-delta.json').read_text());changed={r['id'] for r in delta['rows']};rows=[];additions=[]
 def faces(road):
  out=[];planes=[]
  for tri in ribbon(road)[0]:
   pl=plane(tri)
   if pl is None:continue
   g=Polygon([(x,y) for x,y,h in tri])
   if not g.intersects(retained):continue
   for p in polygons(g.intersection(retained)):
    if p.area>1e-10:out.append(p);planes.append(pl)
  return out,planes
 def h(pl,x,y):return pl[0][2]+pl[1]*(x-pl[0][0])+pl[2]*(y-pl[0][1])
 for road in new['roads']:
  sid=road['tags']['osm_id']
  if sid not in old:
   area=road['buffer'].intersection(retained).area
   if area>1e-8:additions.append({'id':sid,'buffer_entering_retained_area_m2':area})
   continue
  previous=old[sid]
  if sid not in changed and previous['flat_intervals']==road['flat_intervals']:continue
  if not road['buffer'].intersects(retained):continue
  aa,ap=faces(previous);bb,bp=faces(road);a=unary_union(aa);b=unary_union(bb);tree=STRtree(bb);maximum=0;pairs=0
  for i,g in enumerate(aa):
   for j in tree.query(g,predicate='intersects'):
    for x,y in points(g.intersection(bb[int(j)])):
     maximum=max(maximum,abs(h(ap[i],x,y)-h(bp[int(j)],x,y)))
    pairs+=1
  row={'id':sid,'old_clipped_faces':len(aa),'new_clipped_faces':len(bb),'plane_overlap_pairs':pairs,'max_height_difference_m':maximum,'missing_xy_beyond_2mm_m2':a.difference(b.buffer(.002)).area,'excess_xy_beyond_2mm_m2':b.difference(a.buffer(.002)).area}
  row['passes']=maximum<1e-6 and max(row['missing_xy_beyond_2mm_m2'],row['excess_xy_beyond_2mm_m2'])<1e-6;rows.append(row);print(sid,'retained delta',maximum,flush=True)
 report={'status':'actual profile ribbon comparison outside candidate cells; no runtime promotion','baseline_profile_sha256':hashlib.sha256(path.read_bytes()).hexdigest(),'candidate_profile_sha256':delta['candidate_profile_sha256'],'conservative_whole_way_cell_flags':delta['affected_core_cells_outside_candidates'],'changed_way_retained_surface_comparisons':rows,'new_road_widths_entering_retained_scope':additions,'failed':[r for r in rows if not r['passes']],'processing_seconds':time.monotonic()-start,'method':'Actual ribbon triangles clipped to accepted projected scope minus candidate cells. XY unions within 2mm; all overlap polygon vertices test piecewise-linear height extrema. This refines, and does not delete, the conservative full-way flags.'}
 (config['validation']/'retained-profile-support.json').write_text(json.dumps(report,indent=2));print(json.dumps({k:v for k,v in report.items() if k!='changed_way_retained_surface_comparisons'},indent=2));assert not report['failed'] and not additions
if __name__=='__main__':main()
