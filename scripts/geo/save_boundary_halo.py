"""Seal reproducible boundary-halo candidates after actual geometry/browser gates.
No accepted master/runtime payloads are replaced by this checkpoint.
"""
import hashlib,json,pickle,shutil,math,html
from datetime import datetime,timezone
from pathlib import Path
from pipeline_scope import ROOT
from profile_archive import write_archive,load_archive
from ribbon_profiles import knots
from ribbon_geometry import generation_signature
from derived_layers import source_fields

read=lambda p:json.loads(p.read_text())
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()

def main():
 E=ROOT/'data/chennai/experiments/boundary-halo-01';A=ROOT/'data/chennai/expansion/boundary-halo-01';V=E/'validation';O=A/'profiles';D=E/'ribbon-elevations/terrain-pilot';G=ROOT/'public/world/expansion/boundary-halo-01';G.mkdir(parents=True,exist_ok=True)
 merge=read(A/'audit/source-merge.json');base=ROOT/'public/world/manifest.json';assert sha(base)==merge['baseline_manifest_sha256']
 assert sha(ROOT/'data/chennai/master/road-profiles.json.gz')==merge['baseline_profile_sha256']
 for layer,meta in merge['layers'].items():
  assert sha(ROOT/'data/chennai/master'/f'{layer}.geojson')==meta['accepted_sha256']
  assert sha(E/'source'/f'{layer}.geojson')==meta['merged_sha256']
 full=read(V/'ribbon-full-core.json');solver=read(V/'ribbon-constrained-solver.json');support=read(V/'retained-profile-support.json');geometry=read(V/'source-layer-geometry.json');road=read(V/'road-geometry.json')
 assert full['sectors']==4 and not full['errors'] and full['generation_signature']==generation_signature(E/'ribbon-elevations/constrained-profile-cache.pkl')
 assert solver['solver_success'] and not solver['unresolved_crossings'] and not solver['tagged_structure_failures']
 assert solver['retained_core']['baseline_profile_sha256']==merge['baseline_profile_sha256']
 assert not support['failed'] and not support['new_road_widths_entering_retained_scope']
 for r in full['rows']:
  assert not r['triangles_over_10_percent'] and max(r['max_intra_way_height_jump_m'],r['max_shared_node_way_overlap_height_jump_m'])<.01
  assert max(r['missing_xy_area_beyond_2mm_m2'],r['outside_xy_area_beyond_2mm_m2'])<1e-6
 assert not road['missing_way_ids'] and not road['unexpected_way_ids'] and not road['above_tolerance'] and road['missing_length_beyond_2mm_m']==0
 assert geometry['source_footprints']==geometry['represented_unique_footprints']==726 and geometry['max_footprint_deviation_m']<.002
 assert len(geometry['candidate_to_retained_xy_seams'])==8 and all(r['unmatched_road_surface_m']<.02 for r in geometry['candidate_to_retained_xy_seams'])
 rays=read(V/'extension-profile-rays.json');retained=read(V/'extension-retained-vertical-seams.json');mesh=read(V/'profile-mesh-3d.json');terrain=read(V/'terrain-raychecks.json');comparison=read(V/'comparison-summary.json');diagnostic=read(O/'raster-diagnostic.json');browser=read(O/'browser.json');controls=read(O/'underpass-boundary-halo.json')
 assert rays['samples']==2459 and not rays['failed'] and retained['boundaries']==8 and not retained['failed']
 assert mesh['sectors']==4 and not mesh['nonFinite'] and not mesh['roadTrianglesOver10Percent']
 assert terrain['samples']==42 and terrain['portals']==16 and not terrain['failures'] and not terrain['unconnectedSourceEnds']
 assert comparison=={'compared':4,'source_fidelity_passed':3,'needs_investigation':['utm44-209-709']}
 assert diagnostic['detail']['recall_1px']>.97 and diagnostic['actual_mesh']['missing_beyond_2mm_m2']==diagnostic['actual_mesh']['excess_beyond_2mm_m2']==0
 assert not browser['errors'] and len(browser['captures'])==4 and not controls['errors'] and controls['controls']['syntheticVisibilityPauseAndRecovery']
 combined=E/'combined-validation'
 ground=read(combined/'runtime-coverage-surface.json');xy=read(combined/'seams.json');vertical=read(combined/'vertical-seams.json');edges=read(combined/'terrain-seams.json')
 assert ground['sectors']==153 and ground['missing_area_beyond_1mm_m2']==ground['outside_area_beyond_1mm_m2']==0
 assert xy['checks']==vertical['shared_boundaries']==edges['boundaries']==280
 assert xy['failed']==vertical['failed_boundaries']==edges['failed']==edges['ground_mesh_failures']==edges['tile_edge_wall_triangles']==0
 # No new road/road crossing-order inference in the selected four cells.
 selected=set(merge['config']['selected']);local=[r for r in read(V/'ribbon-clearance.json')['rows'] if f"utm44-{math.floor(r['xy'][0]/2000)}-{math.floor(r['xy'][1]/2000)}" in selected];assert not local
 cache=pickle.loads((E/'ribbon-elevations/constrained-profile-cache.pkl').read_bytes());archive=O/'road-profiles.json.gz';profile_meta=write_archive(archive,cache,merge['layers']['roads']['merged_sha256']);restored=load_archive(archive);maxdelta=0
 for a,b in zip(cache['roads'],restored['roads']):
  assert a['xy']==b['xy'] and a['heights']==b['heights'] and a['tags']==b['tags']
  ka,kb=knots(a),knots(b);assert len(ka)==len(kb);maxdelta=max(maxdelta,max((math.dist(x,y) for x,y in zip(ka,kb)),default=0))
 assert maxdelta<1e-9
 W=O/'world';W.mkdir(exist_ok=True);manifest=read(D/'manifest.json');ledger=[]
 for s in manifest['sectors']:
  sid=s['id'];assert source_fields(read(D/f'{sid}.json'))==source_fields(read(E/'world'/f'{sid}.json'))
  for suffix in ['.json','.json.gz']:
   f=D/(sid+suffix);shutil.copy(f,W/f.name);ledger.append({'file':f.name,'sha256':sha(f),'bytes':f.stat().st_size})
 shutil.copy(D/'manifest.json',W/'manifest.json')
 for name in ['road-geometry.json','source-layer-geometry.json','ribbon-full-core.json','ribbon-constrained-solver.json','ribbon-tagged-structures.json','core-profile-delta.json','retained-profile-support.json','ribbon-clearance.json','ribbon-indexed-payload.json','ribbon-vertical-seams.json','terrain-approach-pilot.json','terrain-seams.json','extension-retained-vertical-seams.json','extension-profile-rays.json','profile-mesh-3d.json','terrain-raychecks.json','comparison-summary.json','summary.json']:
  shutil.copy(V/name,O/name)
 shutil.copytree(combined,O/'combined',dirs_exist_ok=True)
 shutil.copytree(D/'comparisons',O/'comparisons',dirs_exist_ok=True);shutil.copytree(E/'validation-detail',O/'raster-detail',dirs_exist_ok=True)
 seal={'id':'boundary-halo-01','status':'validated isolated candidate; accepted runtime integration pending','created_utc':datetime.now(timezone.utc).isoformat(),'sectors':4,'selected_cells':sorted(selected),'additional_area_km2':merge['additional_area_km2'],'candidate_cell_area_km2':16,'proposed_runtime_area_km2':merge['proposed_scope_area_km2'],'baseline_manifest_sha256':merge['baseline_manifest_sha256'],'baseline_profile_sha256':merge['baseline_profile_sha256'],'candidate_manifest_sha256':sha(W/'manifest.json'),'profile_archive':profile_meta,'archive_max_knot_delta_m':maxdelta,'profile_pickle_sha256':sha(E/'ribbon-elevations/constrained-profile-cache.pkl'),'generation_signature':full['generation_signature'],'source_fields_unchanged_from_nominal':True,'files':ledger,'coarse_raster_flag':'utm44-209-709: 85 antialiased road pixels; matched 3072px and actual triangle checks pass; coarse flag retained','limitations':'Source fidelity, not physical completeness, surveyed elevations/clearances, architectural acceptance or hardware performance.'}
 (O/'seal.json').write_text(json.dumps(seal,indent=2))
 # Evidence only: no candidate payloads are installed in the public runtime.
 for name in ['seal.json','road-geometry.json','source-layer-geometry.json','retained-profile-support.json','extension-profile-rays.json','terrain-raychecks.json','raster-diagnostic.json','browser.json','oblique-medium.png','underpass-boundary-halo.json']:
  shutil.copy(O/name,G/name)
 for folder in ['comparisons','raster-detail','browser']:shutil.copytree(O/folder,G/folder,dirs_exist_ok=True)
 shutil.copy(A/'audit/road-graph.json',G/'road-graph.json');shutil.copy(A/'source/acquisition.json',G/'acquisition.json')
 page=(D/'coverage.html').read_text();page=page.replace('ISOLATED SOUTHERN CANDIDATE. Geographic comparisons only; nominal vertical layers have not passed road-profile/terrain validation. Not promoted to the public world.','ISOLATED BOUNDARY COMPLETION CANDIDATE. Four cells; 10.359 km² additional source coverage proposed. Continuous inferred profiles and source/mesh/control checks passed. Accepted runtime integration is pending.')
 intro=f'''<p>746 source road ways / 119.316 km and 726 unique building footprints in these four full cells. Five previously clipped connectors are present; one retains access=private. Do not interpret connectivity as driving permission.</p><p>Three of four coarse raster criteria pass. The coastal flag remains: 85 antialiased pixels, with 99.883% tolerant recall at matched 3072² and zero missing actual road geometry beyond 2 mm. <a href="raster-diagnostic.json">Diagnosis</a> · <a href="raster-detail/utm44-209-709/reference.png">3072² reference</a> · <a href="raster-detail/utm44-209-709/generated.png">3072² render</a></p><p><a href="acquisition.json">Source/license metadata</a> · <a href="road-geometry.json">Road geometry</a> · <a href="source-layer-geometry.json">Buildings/water/coast</a> · <a href="road-graph.json">Source connectivity</a> · <a href="retained-profile-support.json">Retained surface comparison</a> · <a href="extension-profile-rays.json">Road mesh probes</a> · <a href="terrain-raychecks.json">Terrain/portal probes</a> · <a href="seal.json">Candidate seal</a></p><p>Cloud SwiftShader: medium sample {browser['mean_frame_ms']:.2f} ms/frame, 26 draw calls, 69,251 triangles, six resident cells. Software rendering; not smooth hardware acceptance. <a href="browser.json">Measurement</a> · <a href="underpass-boundary-halo.json">Touch/resize/focus checks</a></p><img src="oblique-medium.png" alt="Boundary candidate, actual Cloud WebGL oblique view" style="max-width:100%">'''
 (G/'index.html').write_text(page.replace('<h1>Chennai · geographic comparison atlas</h1>','<h1>Boundary completion · four-cell evidence</h1>'+intro));print(json.dumps({k:v for k,v in seal.items() if k!='files'},indent=2))
if __name__=='__main__':main()
