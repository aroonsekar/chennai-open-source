"""Record exact validated candidate bytes without modifying public world data."""
import json,hashlib
from pathlib import Path
from datetime import datetime,timezone
from ribbon_geometry import generation_signature
from derived_layers import source_fields,DERIVED_FIELDS
R=Path(__file__).resolve().parents[2];V=R/'data/chennai/validation';D=R/'data/chennai/experiments/ribbon-elevations/terrain-pilot';O=R/'public/world'
def read(name):return json.load(open(V/name))
def require(ok,reason):
 if not ok:raise RuntimeError(reason)
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
full=read('ribbon-full-core.json');require(full['sectors']==117 and not full['errors'],'Incomplete generation')
require(full['generation_signature']==generation_signature(D.parent/'constrained-profile-cache.pkl'),'Generation signature is stale')
for r in full['rows']:
 require(r['triangles_over_10_percent']==0 and max(r['max_intra_way_height_jump_m'],r['max_shared_node_way_overlap_height_jump_m'])<=.01,'Road surface defect')
 require(max(r['missing_xy_area_beyond_2mm_m2'],r['outside_xy_area_beyond_2mm_m2'])<.000001,'Source road footprint discrepancy')
solver=read('ribbon-constrained-solver.json');require(solver['solver_success'] and solver['unresolved_crossings']==0 and solver['tagged_structure_failures']==0,'Solver checks failed')
mesh=read('ribbon-terrain-mesh-3d.json');require(mesh['sectors']==117 and mesh['nonFinite']==0 and mesh['roadTrianglesOver10Percent']==0,'Actual mesh checks failed')
seams=read('ribbon-vertical-seams.json');require(seams['shared_boundaries']==212 and not seams['failed_boundaries'],'Vertical seams failed')
maps=read('ribbon-map-comparisons.json');require(maps['sectors']==117 and maps['passed']==117 and not maps['failed'],'Matched maps failed')
terrain=read('terrain-approach-pilot.json');require(terrain['sectors']==117,'Incomplete terrain')
for r in terrain['reports']:
 require(all(r.get(k,0)<.000001 for k in ['cut_water_overlap_m2','source_tunnel_roof_cut_area_m2','cut_beyond_negative_road_tolerance_m2','ground_reconstruction_difference_beyond_2mm_m2']),'Terrain polygon defect')
rays=read('terrain-raychecks.json');require(not rays['failures'] and rays['samples']>=700 and rays['portals']>=500,'Terrain rays failed')
edges=read('terrain-seams.json');require(edges['boundaries']==212 and edges['failed']==0 and edges['ground_mesh_failures']==0 and edges['tile_edge_wall_triangles']==0,'Terrain edge/mesh failure')
crossings=read('ribbon-crossing-rays.json');require(crossings['samples']==330 and not crossings['failed'],'Actual crossing mismatch')
browsers=['underpass-terrain-pilot.json','ribbon-terrain-anna-browser.json','ribbon-terrain-kathipara-browser.json']
for file in browsers:
 b=read(file);require(not b['errors'] and not b['stats']['errors'],'Browser failure: '+file)
allowed=DERIVED_FIELDS;rows=[]
for sector in json.load(open(D/'manifest.json'))['sectors']:
 p=D/(sector['id']+'.json');base=json.load(open(O/p.name));data=json.load(open(p))
 require(source_fields(data)==source_fields(base),'Original source fields changed: '+p.name)
 require(set(data)-set(base)<=allowed,'Unexpected new field: '+p.name)
 rows.append({'id':sector['id'],'sha256':sha(p),'bytes':p.stat().st_size})
require(len(rows)==117,'Incomplete candidate')
reports=['ribbon-full-core.json','ribbon-constrained-solver.json','ribbon-tagged-structures.json','ribbon-terrain-mesh-3d.json','ribbon-vertical-seams.json','ribbon-map-comparisons.json','terrain-approach-pilot.json','terrain-raychecks.json','terrain-seams.json','ribbon-crossing-rays.json','ribbon-indexed-payload.json','ribbon-terrain-payload.json',*browsers]
result={'status':'validated candidate, not promoted','date':datetime.now(timezone.utc).isoformat(),'generation_signature':full['generation_signature'],'candidate_manifest_sha256':sha(D/'manifest.json'),'source_fields_unchanged':True,'sectors':rows,'reports':{name:sha(V/name) for name in reports},'limitations':['Inferred visual elevations, not surveyed clearance','Two tunnel source endpoints have no extracted driveable exterior approach','Crossing samples do not certify whole deck widths, thickness or railway elevations','Full master coastal world and architectural landmark acceptance remain incomplete']}
(V/'ribbon-promotion-candidate.json').write_text(json.dumps(result,indent=2));print('Sealed',len(rows),'candidate sectors; public data unchanged')
