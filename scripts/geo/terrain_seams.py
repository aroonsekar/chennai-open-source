"""Check exposed ground intervals and reject artificial tile-edge walls."""
import json,os
from pathlib import Path
from shapely.geometry import LineString,Polygon
from shapely.ops import unary_union,transform
from terrain_approaches import geometry
from vertical_seams import compare
from mesh_encoding import triangles
from pipeline_scope import profile_settings
from sector_edges import common_edge,height_mask
R=Path(__file__).resolve().parents[2];CONFIG=profile_settings();D=Path(os.environ.get('WORLD_DATA_ROOT',CONFIG['experiment']/'terrain-pilot'));manifest=json.load(open(D/'manifest.json'));bycell={};rows=[];curtains=[];coverage_checks=[]
for s in manifest['sectors']:
 data=json.load(open(D/(s['id']+'.json')));g=unary_union([geometry(r) for r in data.get('terrainSurface',data['coverage'])]);ox,oy=data['origin'];edges={}
 if data.get('terrainMesh'):
  actual=unary_union([Polygon([(p[0],p[2]) for p in tri]) for layer in data['terrainMesh'] for tri in triangles(layer)])
  missing=g.difference(actual.buffer(.002)).area;excess=actual.difference(g.buffer(.002)).area
  coverage_checks.append({'id':s['id'],'missing_beyond_2mm_m2':missing,'excess_beyond_2mm_m2':excess,'passes':missing<.000001 and excess<.000001})
 for side,line in [('west',[(0,0),(0,2000)]),('east',[(2000,0),(2000,2000)]),('north',[(0,0),(2000,0)]),('south',[(0,2000),(2000,2000)])]:
  edge=g.intersection(LineString(line));edges[side]=transform(lambda x,z:(oy-z,-.25),edge) if side in ['west','east'] else transform(lambda x,z:(ox+x,-.25),edge)
 bycell[tuple(map(int,s['id'].split('-')[1:]))]=(s['id'],edges,data)
 for layer in data.get('terrainWalls',[]):
  for tri in triangles(layer):
   if any(all(abs(p[axis]-value)<.0001 for p in tri) for axis,value in [(0,0),(0,2000),(2,0),(2,2000)]):curtains.append(s['id'])
for (x,y),(id,edges,data) in bycell.items():
 for cell,side,opposite in [((x+1,y),'east','west'),((x,y+1),'north','south')]:
  if cell not in bycell:continue
  other,neighbor,other_data=bycell[cell];edge=common_edge(data,other_data,side);mask=height_mask(edge,side);rows.append({'a':id,'b':other,'common_coverage_edge_m':edge.length,**compare(edges[side].intersection(mask),neighbor[opposite].intersection(mask))})
report={'boundaries':len(rows),'failed':sum(not r['passes'] for r in rows),'tile_edge_wall_triangles':len(curtains),'wall_sectors':sorted(set(curtains)),'rows':rows,'ground_mesh_checks':coverage_checks,'ground_mesh_failures':sum(not c['passes'] for c in coverage_checks)};Path(os.environ.get('WORLD_SEAM_REPORT',CONFIG['validation']/'terrain-seams.json')).write_text(json.dumps(report,indent=2));print(json.dumps({k:v for k,v in report.items() if k not in ['rows','ground_mesh_checks']},indent=2))
if report['failed'] or curtains or report['ground_mesh_failures']:raise RuntimeError('Terrain seam check failed')
