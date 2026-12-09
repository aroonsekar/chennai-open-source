"""Seal a measured southern-band candidate; all runtime files remain unchanged."""
import hashlib,json,pickle,shutil,math
from datetime import datetime,timezone
from pipeline_scope import ROOT
from profile_archive import write_archive,load_archive
from ribbon_profiles import knots
from ribbon_geometry import generation_signature
from derived_layers import source_fields
read=lambda p:json.loads(p.read_text())
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()

def main(identifier):
 assert __import__('re').fullmatch(r'south-[0-9]{2}',identifier)
 E=ROOT/'data/chennai/experiments'/identifier;A=ROOT/'data/chennai/expansion'/identifier;V=E/'validation';O=A/'profiles';D=E/'ribbon-elevations/terrain-pilot';G=ROOT/'public/world/expansion'/identifier
 merge=read(A/'audit/source-merge.json');closure=read(A/'audit/render-closure.json');selected=set(closure['selected_cells']);manifest=read(D/'manifest.json');assert selected=={s['id'] for s in manifest['sectors']}
 proposal=read(A/'proposal.json');base=read(ROOT/'public/world/manifest.json');base_ids={s['id'] for s in base['sectors']};count=len(selected);combined_count=len(base_ids|selected);new_count=len(selected-base_ids);replaced_count=len(selected&base_ids)
 assert selected and new_count==proposal['new_loading_cells'] and combined_count==proposal['proposed_runtime_cells']
 assert sha(ROOT/'public/world/manifest.json')==merge['baseline_manifest_sha256']==closure['baseline_manifest_sha256']
 assert sha(ROOT/'data/chennai/master/road-profiles.json.gz')==merge['baseline_profile_sha256']
 for layer,meta in merge['layers'].items():
  assert sha(ROOT/'data/chennai/master'/f'{layer}.geojson')==meta['accepted_sha256']
  assert sha(E/'source'/f'{layer}.geojson')==meta['merged_sha256']
 full=read(V/'ribbon-full-core.json');solver=read(V/'ribbon-constrained-solver.json');support=read(V/'retained-profile-support.json');geometry=read(V/'source-layer-geometry.json');road=read(V/'road-geometry.json')
 assert full['sectors']==count and not full['errors'] and full['generation_signature']==generation_signature(E/'ribbon-elevations/constrained-profile-cache.pkl')
 assert solver['solver_success'] and not solver['unresolved_crossings'] and not solver['tagged_structure_failures']
 assert solver['retained_core']['baseline_profile_sha256']==merge['baseline_profile_sha256']
 assert not support['failed'] and not support['new_road_widths_entering_retained_scope']
 for r in full['rows']:
  assert not r['triangles_over_10_percent'] and max(r['max_intra_way_height_jump_m'],r['max_shared_node_way_overlap_height_jump_m'])<.01
  assert max(r['missing_xy_area_beyond_2mm_m2'],r['outside_xy_area_beyond_2mm_m2'])<1e-6
 assert road['expected_way_ids']==road['represented_way_ids'] and not road['missing_way_ids'] and not road['unexpected_way_ids'] and not road['above_tolerance'] and road['missing_length_beyond_2mm_m']==0
 assert geometry['source_footprints']==geometry['represented_unique_footprints'] and geometry['max_footprint_deviation_m']<.002
 assert not geometry['failed_candidate_to_retained_xy_seams']
 rays=read(V/'extension-profile-rays.json');retained=read(V/'extension-retained-vertical-seams.json');mesh=read(V/'profile-mesh-3d.json');terrain=read(V/'terrain-raychecks.json');cross=read(V/'ribbon-crossing-rays.json');comparison=read(V/'comparison-summary.json');browser=read(O/'browser/browser.json');controls=read(O/f'underpass-{identifier}.json');flight=read(O/'browser/continuous-flight-report.json');stress=read(O/'browser/stress-report.json');optional=read(O/'optional-overlap-regression.json')
 assert rays['samples']==read(V/'extension-profile-probes.json')['samples'] and not rays['failed'] and retained['boundaries']>0 and not retained['failed']
 assert mesh['sectors']==count and not mesh['nonFinite'] and not mesh['roadTrianglesOver10Percent']
 assert terrain['portals']==sum(len(r['portals']) for r in read(V/'terrain-probes.json')['rows']) and not terrain['failures'] and not terrain['unconnectedSourceEnds']
 assert cross['samples']==len(read(V/'ribbon-crossing-probes.json')['rows']) and not cross['failed']
 diagnostics={}
 if (O/'sea-raster-diagnostic.json').exists():
  diagnostic=read(O/'sea-raster-diagnostic.json');assert diagnostic['status']=='geometry verified; raster sampling flag retained'
  assert diagnostic['crop']['recall_1px']>.97 and diagnostic['maximum_unmatched_pixel_center_distance_from_boundary_pixels']<1 and diagnostic['all_coarse_outliers_match_blend_with_1byte_rounding']
  mesh_check=diagnostic['actual_mesh'];assert mesh_check['boundary_deviation_m']<.002 and mesh_check['missing_beyond_2mm_m2']==mesh_check['excess_beyond_2mm_m2']==0
  for path,digest in diagnostic['proof_hashes'].items():assert sha(ROOT/path)==digest
  diagnostics[diagnostic['id']]='sea-raster-diagnostic.json'
 assert comparison=={'compared':count,'source_fidelity_passed':count-len(diagnostics),'needs_investigation':sorted(diagnostics)}
 assert not browser['errors'] and len(browser['captures'])==count and not controls['errors'] and controls['controls']['syntheticVisibilityPauseAndRecovery']
 assert not flight['errors'] and flight['outward_distance_m']>4500 and flight['maximum_rebase_drift_m']==0 and any(s['lonlat'][1]<proposal['selection_bbox_wgs84'][3]-.01 for s in flight['samples'])
 assert len(stress['cycles'])==5 and len(stress['locations'])==9 and not stress['errors'] and all(0<s['resident']<=4 and s['triangles']>0 and s['cache']<=16 and not s['errors'] for s in stress['cycles'])
 assert stress['high']['resident']>4 and stress['high']['triangles']>0 and stress['recovered']['resident']>0
 coast=read(V/'coastline-side-validation.json');assert coast['status']=='pass' and min(coast['checked'].values())>0 and not coast['failed_side_probes'] and not coast['failed_retained_cells']
 assert optional['fragments_checked']==4330 and not optional['new_overlaps_above_1e_6_m2']
 combined=E/'combined-validation';ground=read(combined/'runtime-coverage-surface.json');xy=read(combined/'seams.json');vertical=read(combined/'vertical-seams.json');edges=read(combined/'terrain-seams.json')
 assert ground['sectors']==combined_count and ground['missing_area_beyond_1mm_m2']==ground['outside_area_beyond_1mm_m2']==0
 assert xy['checks']==vertical['shared_boundaries']==edges['boundaries'] and xy['checks']>0
 assert xy['failed']==vertical['failed_boundaries']==edges['failed']==edges['ground_mesh_failures']==edges['tile_edge_wall_triangles']==0
 graph=read(A/'audit/road-graph.json');clipping=read(V/'graph-clipping-audit.json')
 assert graph['source_roads_sha256']==merge['layers']['roads']['merged_sha256']
 assert not clipping['failed_above_2mm'] and not clipping['node_coordinate_disagreements'] and clipping['source_ways']==merge['layers']['roads']['merged_unique_records']
 cache=pickle.loads((E/'ribbon-elevations/constrained-profile-cache.pkl').read_bytes());archive=O/'road-profiles.json.gz';profile_meta=write_archive(archive,cache,merge['layers']['roads']['merged_sha256']);restored=load_archive(archive);maxdelta=0
 assert len(restored['roads'])==merge['layers']['roads']['merged_unique_records']
 for a,b in zip(cache['roads'],restored['roads']):
  assert a['xy']==b['xy'] and a['heights']==b['heights'] and a['tags']==b['tags']
  ka,kb=knots(a),knots(b);assert len(ka)==len(kb);maxdelta=max(maxdelta,max((math.dist(x,y) for x,y in zip(ka,kb)),default=0))
 assert maxdelta<1e-9
 W=O/'world';W.mkdir(exist_ok=True);ledger=[]
 for s in manifest['sectors']:
  sid=s['id'];assert source_fields(read(D/f'{sid}.json'))==source_fields(read(E/'world'/f'{sid}.json'))
  for suffix in ['.json','.json.gz']:
   f=D/(sid+suffix);shutil.copy(f,W/f.name);ledger.append({'file':f.name,'sha256':sha(f),'bytes':f.stat().st_size})
 shutil.copy(D/'manifest.json',W/'manifest.json')
 names=['coastline-side-validation.json','road-geometry.json','source-layer-geometry.json','ribbon-full-core.json','ribbon-constrained-solver.json','ribbon-tagged-structures.json','core-profile-delta.json','retained-profile-support.json','ribbon-clearance.json','ribbon-crossing-rays.json','ribbon-indexed-payload.json','terrain-approach-pilot.json','extension-retained-vertical-seams.json','extension-profile-rays.json','profile-mesh-3d.json','terrain-raychecks.json','comparison-summary.json','summary.json','graph-clipping-audit.json']
 if diagnostics:names.append('sea-raster-diagnostic.json')
 for name in names:
  if name!='sea-raster-diagnostic.json':shutil.copy(V/name,O/name)
 shutil.copytree(combined,O/'combined',dirs_exist_ok=True);shutil.copytree(D/'comparisons',O/'comparisons',dirs_exist_ok=True)
 seal={'id':identifier,'status':'validated isolated candidate; runtime integration pending','created_utc':datetime.now(timezone.utc).isoformat(),'sectors':count,'new_cells':new_count,'replaced_cells':replaced_count,'selected_cells':sorted(selected),'additional_area_km2':merge['additional_area_km2'],'candidate_cell_coverage_km2':geometry['selected_area_km2'],'proposed_runtime_area_km2':merge['proposed_scope_area_km2'],'baseline_manifest_sha256':merge['baseline_manifest_sha256'],'baseline_profile_sha256':merge['baseline_profile_sha256'],'candidate_manifest_sha256':sha(W/'manifest.json'),'profile_archive':profile_meta,'archive_max_knot_delta_m':maxdelta,'profile_pickle_sha256':sha(E/'ribbon-elevations/constrained-profile-cache.pkl'),'generation_signature':full['generation_signature'],'raster_diagnostics':diagnostics,'source_fields_unchanged_from_nominal':True,'files':ledger,'evidence':{name:sha(O/name) for name in names},'limitations':'OSM source fidelity, not physical completeness, surveyed elevations/clearances, architectural acceptance or hardware performance. Retained cells keep their previous generation recipes and bytes; this version fixes closed-loop ribbon joins in regenerated cells.'}
 (O/'seal.json').write_text(json.dumps(seal,indent=2));G.mkdir(parents=True,exist_ok=True)
 for name in ['seal.json',*names,'optional-overlap-regression.json',f'underpass-{identifier}.json']:shutil.copy(O/name,G/name)
 for folder in ['comparisons','browser','combined']:shutil.copytree(O/folder,G/folder,dirs_exist_ok=True)
 if diagnostics:shutil.copytree(O/'sea-detail',G/'sea-detail',dirs_exist_ok=True)
 if (A/'audit/new-islands').exists():shutil.copytree(A/'audit/new-islands',G/'new-islands',dirs_exist_ok=True)
 shutil.copy(A/'audit/road-graph.json',G/'road-graph.json');shutil.copy(A/'source/acquisition.json',G/'acquisition.json');shutil.copy(A/'audit/render-closure.json',G/'render-closure.json')
 page=(D/'coverage.html').read_text().replace('ISOLATED SOUTHERN CANDIDATE. Geographic comparisons only; nominal vertical layers have not passed road-profile/terrain validation. Not promoted to the public world.',f'ISOLATED {identifier.upper()} CANDIDATE. {count} regenerated cells, including {new_count} new cells and {replaced_count} retained replacements. {merge["additional_area_km2"]:.3f} km² additional source coverage proposed; accepted runtime integration is pending.')
 intro=f'''<p>All {count} cells pass primary source geometry checks; {comparison['source_fidelity_passed']} coarse raster comparisons pass and {len(diagnostics)} sampling flag(s) retain a separate actual-mesh/matched-crop diagnosis; {road['expected_way_ids']:,} source ways / {road['source_road_length_m']/1000:.3f} km and {geometry['source_footprints']:,} unique footprints preserved inside this rebuild set. Source building coverage is sparse. Heights and road widths can be inferred. Full coastal corridors and architectural recognition remain incomplete.</p><p><a href="seal.json">Sealed evidence</a> · <a href="acquisition.json">Source/license record</a> · <a href="road-graph.json">Topology</a> · <a href="source-layer-geometry.json">Footprints/water/coast</a> · <a href="extension-profile-rays.json">{rays['samples']:,} height probes</a> · <a href="terrain-raychecks.json">Terrain/portal probes</a> · <a href="render-closure.json">Measured rebuild boundary</a></p><p><a href="browser/browser.json">Software WebGL measurements</a> · <a href="browser/continuous-flight-report.json">Actual keyboard travel</a> · <a href="browser/stress-report.json">Repeated loading</a> · <a href="underpass-{identifier}.json">Touch/focus recovery</a>. These candidate checks use test-only HTTP substitution. They are not public integration or physical GPU/mobile performance results.</p><p>Medium sample: {browser['mean_frame_ms']:.2f} ms/frame. No claim of smooth hardware performance. The current cyclic-join road recipe is reused; earlier rejected iterations remain in the source repository.</p><img src="browser/oblique-medium.png" alt="Actual candidate Cloud WebGL view" style="max-width:100%">'''
 if diagnostics:intro+='<p><a href="sea-raster-diagnostic.json">Retained sea raster flag and actual geometry diagnosis</a> · <a href="sea-detail/index.html">Matched full-sector/crop evidence</a></p>'
 intro+='<p><a href="coastline-side-validation.json">Independent shoreline-side / retained-sea checks</a></p>'
 if (A/'audit/new-islands').exists():intro+='<p><a href="new-islands/expanded-reference-review.json">New road-island source review</a></p>'
 (G/'index.html').write_text(page.replace('<h1>Chennai · geographic comparison atlas</h1>',f'<h1>{identifier.title()} · geographic evidence</h1>'+intro));print(json.dumps({k:v for k,v in seal.items() if k not in ['files','evidence']},indent=2))
if __name__=='__main__':
 import argparse
 parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('identifier');args=parser.parse_args();main(args.identifier)
