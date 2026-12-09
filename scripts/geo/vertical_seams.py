"""Compare actual generated road triangle edges in metre-height seam planes."""
import math,json,os
from pathlib import Path
from shapely.geometry import LineString,GeometryCollection
from shapely import union_all
from mesh_encoding import triangles
from pipeline_scope import profile_settings
from sector_edges import common_edge,height_mask

def road_edges(data):
 edges={side:[] for side in ['west','east','north','south']};ox,oy=data['origin']
 for layer in data.get('roadMesh',[]):
  for tri in triangles(layer):
   for side,axis,value in [('west',0,0),('east',0,2000),('north',2,0),('south',2,2000)]:
    on=[p for p in tri if abs(p[axis]-value)<1e-7]
    if len(on)<2:continue
    line=[(oy-z if axis==0 else ox+x,h) for x,h,z in on]
    if any(math.dist(line[0],p)>1e-7 for p in line[1:]):edges[side].append(LineString(line))
 return {side:union_all(lines,grid_size=.0001) if lines else GeometryCollection() for side,lines in edges.items()}

def compare(a,b,tolerance=.002):
 if a.is_empty and b.is_empty:return {'hausdorff_m':0,'a_missing_beyond_tolerance_m':0,'b_missing_beyond_tolerance_m':0,'passes':True}
 if a.is_empty or b.is_empty:return {'hausdorff_m':None,'a_missing_beyond_tolerance_m':a.length,'b_missing_beyond_tolerance_m':b.length,'passes':False}
 deviation=a.hausdorff_distance(b);missing_a=a.difference(b.buffer(tolerance)).length;missing_b=b.difference(a.buffer(tolerance)).length
 return {'hausdorff_m':deviation,'a_missing_beyond_tolerance_m':missing_a,'b_missing_beyond_tolerance_m':missing_b,'passes':deviation<=tolerance and missing_a<1e-5 and missing_b<1e-5}

def main():
 R=Path(__file__).resolve().parents[2];CONFIG=profile_settings();D=Path(os.environ.get('WORLD_DATA_ROOT',CONFIG['experiment']/'constrained'));manifest=json.load(open(D/'manifest.json'));cache={};data_by_cell={};bycell={tuple(map(int,s['id'].split('-')[1:])):s for s in manifest['sectors']};rows=[]
 for cell,s in bycell.items():
  data_by_cell[cell]=json.load(open(D/(s['id']+'.json')));cache[cell]=road_edges(data_by_cell[cell])
 for (x,y),s in bycell.items():
  for other,side,opposite in [((x+1,y),'east','west'),((x,y+1),'north','south')]:
   if other not in cache:continue
   edge=common_edge(data_by_cell[(x,y)],data_by_cell[other],side);mask=height_mask(edge,side)
   raw_a,raw_b=cache[(x,y)][side],cache[other][opposite];a,b=raw_a.intersection(mask),raw_b.intersection(mask);row={'a':s['id'],'b':bycell[other]['id'],'side':side,'common_coverage_edge_m':edge.length,'unpaired_world_edge_road_m':raw_a.difference(mask).length+raw_b.difference(mask).length,**compare(a,b)};rows.append(row)
   if not row['passes']:(D/(s['id']+'-'+side+'-seam.wkt')).write_text(a.wkt+'\n'+b.wkt)
 report={'status':'actual runtime meshes; inferred elevations, not survey verification' if os.environ.get('WORLD_DATA_ROOT') else 'isolated inferred-elevation meshes; not geographic survey verification','shared_boundaries':len(rows),'failed_boundaries':sum(not r['passes'] for r in rows),'max_hausdorff_m':max((r['hausdorff_m'] or 0 for r in rows),default=0),'tolerance_m':.002,'method':'Actual JSON triangle edges compared in the horizontal-coordinate/elevation plane; source overlap layers retained. Comparisons use shared polygonal coverage; unpaired world-edge lengths are reported separately. Empty/nonempty mismatches inside shared coverage fail.','rows':rows}
 Path(os.environ.get('WORLD_SEAM_REPORT',CONFIG['validation']/'ribbon-vertical-seams.json')).write_text(json.dumps(report,indent=2));print(json.dumps({k:v for k,v in report.items() if k!='rows'},indent=2))
 if report['failed_boundaries']:raise RuntimeError('Vertical seam acceptance failed')
if __name__=='__main__':main()
