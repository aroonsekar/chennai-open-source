"""Current installed boundary checkpoint with explicit inherited/fresh evidence."""
import hashlib,json,shutil
from collections import Counter
from pathlib import Path
from datetime import datetime,timezone
R=Path(__file__).resolve().parents[2];V=R/'data/chennai/validation';W=R/'public/world';B=V/'browser/boundary-halo-01';A=R/'data/chennai/expansion/boundary-halo-01'
read=lambda p:json.loads(p.read_text())
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()

def main():
 m=read(W/'manifest.json');integration=read(V/'boundary-halo-01-integration.json');g=read(V/'road-geometry.json');xy=read(V/'seams.json');vertical=read(V/'runtime-vertical-seams.json');terrain=read(V/'runtime-terrain-seams.json');mesh=read(V/'runtime-mesh-3d.json');ground=read(V/'runtime-coverage-surface.json');maps=read(V/'comparison-summary.json');browser=read(B/'report.json');stress=read(B/'stress-report.json');flight=read(B/'continuous-flight-report.json');identity=read(B/'capture-identity.json');graph=read(V/'boundary-halo-01-road-graph.json');optional=read(B/'optional-overlap-regression.json')
 assert len(m['sectors'])==mesh['sectors']==ground['sectors']==maps['compared']==153
 assert sha(W/'manifest.json')==integration['manifest_sha256']
 assert g['expected_way_ids']==g['represented_way_ids']==45546 and not g['missing_way_ids'] and not g['unexpected_way_ids'] and not g['above_tolerance'] and not g['missing_length_beyond_2mm_m']
 assert xy['checks']==vertical['shared_boundaries']==terrain['boundaries']==280 and xy['failed']==vertical['failed_boundaries']==terrain['failed']==0
 assert not mesh['nonFinite'] and not mesh['roadTrianglesOver10Percent'] and not terrain['ground_mesh_failures'] and not terrain['tile_edge_wall_triangles']
 assert not ground['missing_area_beyond_1mm_m2'] and not ground['outside_area_beyond_1mm_m2']
 assert maps['source_fidelity_passed']==152 and maps['needs_investigation']==['utm44-209-709']
 assert browser['rendered']==4 and set(browser['sectors'])==set(integration['replaced_cells']) and not browser['errors']
 assert len(identity['actual_public_captures'])==4 and all(x['public_capture_byte_identical_to_sealed_candidate'] for x in identity['actual_public_captures'])
 for sid,hashes in integration['untouched_cells'].items():
  for suffix,digest in hashes.items():assert sha(W/(sid+suffix))==digest
 assert len(integration['untouched_cells'])==149
 assert not stress['errors'] and len(stress['locations'])==9 and len(stress['cycles'])==5 and len(stress['boundaryVisits'])==20
 assert all(x['resident']<=4 and x['cache']<=16 and not x['errors'] for x in stress['cycles']) and stress['recovered']['geometries']<=stress['cycles'][-1]['geometries']+2
 assert not flight['errors'] and flight['outward_distance_m']>4500 and flight['maximum_rebase_drift_m']==0
 assert any(s['lonlat'][1]<12.84 and 'utm44-208-709' in s['sectors'] for s in flight['samples'])
 assert graph['source_roads_sha256']==sha(R/'data/chennai/master/roads.geojson') and graph['full_source']['components']==51 and graph['clipped_proposed_scope']['components']==81
 assert not optional['new_overlaps_above_1e_6_m2']
 metrics=[read(V/s['id']/'metrics.json') for s in m['sectors']];unique={}
 for s in m['sectors']:
  for item in read(W/f"{s['id']}.json")['buildings']:unique[item['id']]=item
 assert len(unique)==218186
 summary={'runtime_area_km2':integration['coverage_area_km2'],'sectors':153,'road_source_length_m':g['source_road_length_m'],'road_missing_length_m':0,'max_building_coordinate_deviation_m':max(r['max_footprint_hausdorff_m'] for r in metrics),'source_road_graph':graph['full_source'],'clipped_road_graph':graph['clipped_proposed_scope'],'unique_building_footprints':len(unique),'height_provenance':dict(Counter(i['height_source'] for i in unique.values())),'generated_bytes':sum(s['bytes'] for s in m['sectors']),'compressed_bytes':sum(s['compressedBytes'] for s in m['sectors']),'per_sector':metrics,'capture_basis':{'fresh_public_cells':4,'unchanged_payloads_with_inherited_captures':149,'all_current_comparisons':153},'note':'Source-fidelity checkpoint, not full Mission 01, physical completeness or architectural acceptance. Exact projected coverage; inferred footprint preview remains separate.'}
 (V/'summary.json').write_text(json.dumps(summary,indent=2))
 integration.update(status='public source/runtime regression passed; architectural acceptance pending',verified_utc=datetime.now(timezone.utc).isoformat(),regression={'source_ways':45546,'unique_footprints':218186,'fresh_public_captures':4,'retained_payloads_verified':149,'coarse_raster_passes':152,'diagnosed_coarse_flag_pixels':85,'shared_covered_seams':280,'mesh_vertices':mesh['vertices'],'keyboard_outward_m':flight['outward_distance_m'],'keyboard_rebase_drift_m':0,'resource_visits':45})
 (V/'boundary-halo-01-integration.json').write_text(json.dumps(integration,indent=2))
 text=f'''# Current Chennai world validation

**153 streamed cells / {integration['coverage_area_km2']:.6f} km², including offshore area. Mission 01 remains incomplete.** Four partial cells now include 10.358575 km² additional real source coverage. Full coastal corridors, physical completeness and landmark architecture remain unfinished.

- {g['represented_way_ids']:,} source road ways / {g['source_road_length_m']/1000:.6f} km represented. Zero missing/unexpected IDs or missing length beyond 2 mm; maximum centreline deviation {g['max_centreline_hausdorff_m']:.9f} m. This is import quantisation, not survey accuracy.
- {len(unique):,} unique OSM building footprints. New four-cell footprint/source checks pass; the other 149 payloads and their source-fidelity evidence are unchanged. Maximum recorded clipped footprint deviation {summary['max_building_coordinate_deviation_m']:.9f} m. Heights: {json.dumps(summary['height_provenance'])}.
- Full source graph: {graph['full_source']['nodes']:,} nodes, {graph['full_source']['edges']:,} edges, 51 components. Exact-scope clipped graph: {graph['clipped_proposed_scope']['nodes']:,} nodes, {graph['clipped_proposed_scope']['edges']:,} edges, 81 components. Five targeted boundary connectors are now present, including a private road. Additional source islands can increase component count; this is not traffic/access certification. The excluded unpaved-track policy remains separate.
- All 280 shared-covered road-surface, actual-height and terrain seams pass. Independently checked coverage has no missing/excess area beyond 1 mm. Two earlier flags at unacquired neighbour areas remain saved; these portions are outer acquisition edges. Missing surfaces/height jumps within shared coverage still fail.
- Full actual Three.js geometry: {mesh['vertices']:,} vertices, 0 nonfinite coordinates, 0 road triangles above 10% grade; maximum measured grade {mesh['maxRoadTriangleSlope']*100:.6f}%. Inferred widths/elevations are not surveyed. Candidate evidence additionally includes 2,459 road rays, 42 opening probes and 16 portal probes for the new inferred approach cut.
- Current comparison gallery contains all 153 cells: **four freshly captured through production loading; 149 prior captures retained against byte-identical payloads**. 152 coarse raster criteria pass. Coastal 209-709 retains 85 antialiased road-color outliers; matched 3072² recall 99.8833% and 608 actual triangles show no missing/excess area beyond 2 mm. Do not reuse the earlier eight-pixel diagnosis for the expanded cell.
- Production browser: startup/core visits, four replacement captures, touch, resize, blur and synthetic hidden-tab pause/recovery pass without errors. All four public source captures are byte-identical to the sealed candidate captures. Cloud ANGLE SwiftShader; physical GPU/mobile validation is unavailable here.
- Actual keyboard travel covers {flight['outward_distance_m']:.3f} m into new cell 208-709 below the former 12.84° N boundary, then returns within {flight['final_distance_from_start_m']:.3f} m. One origin rebase, zero measured drift. Initial atlas.visit selects the start only; no route substitutions or teleports during either leg.
- Five cycles × nine locations (45 visits plus returns) keep Central geometry counts at {[x['geometries'] for x in stress['cycles']]}; High-to-Low recovery passes. See performance report for software timings and heap limits.
- Optional blue footprint pilot remains off by default and explicitly unverified: 4,247 candidates / 4,330 fragments. All fragments rechecked against newly acquired road/building/water/park geometries: zero new overlaps above 1e-6 m². Six-metre preview heights remain illustrative.

Known source/model flags: {sum(x['building_road_overlap_count'] for x in metrics):,} sector-local building/road overlaps and {sum(x['building_water_overlap_count'] for x in metrics):,} water overlaps, including repeated edge fragments. Unique physical conflict review is incomplete. Central facade footprint and Fort orientation remain unresolved; existing source-bounded landmark studies do not constitute complete architectural acceptance. Canonical OMR/ECR routes and full master reconstruction remain open.

Evidence: `data/chennai/validation/boundary-halo-01-integration.json`, `road-geometry.json`, `boundary-halo-01-road-graph.json`, `runtime-vertical-seams.json`, `runtime-terrain-seams.json`, `runtime-mesh-3d.json`, `runtime-coverage-surface.json`, `browser/boundary-halo-01/`, and `/world/coverage.html`. Candidate acquisition/iterations remain in `data/chennai/expansion/boundary-halo-01/`; historical 470.205 km² runtime, reports, four previous payloads and portable profile archive are preserved in `runtime-history/south-153/`. Earlier source GeoJSON is available at {integration['previous_checkpoint_commit']}.
'''
 (R/'VALIDATION_REPORT.md').write_text(text)
 from report_southern_footprints import append_report
 append_report()
 visits=[{'name':'Central startup',**browser['startup']},*browser['visits']];table='\n'.join(f"| {x['name']} | {x['frameTimeMean']:.2f} | {1000/x['frameTimeMean']:.1f} | {x['drawCalls']} | {x['triangles']:,} | {x['resident']} |" for x in visits);heaps=[x['heapBytes']/1e6 for x in stress['cycles']]
 (R/'PERFORMANCE_REPORT.md').write_text(f'''# Current runtime performance evidence

Cloud Chromium / ANGLE SwiftShader, 1280×900. **Software-rendering measurements, not smooth hardware/mobile acceptance.** Short telemetry windows and forced-GC retained-heap samples have different purposes.

| Production view, Low | Mean ms/frame | Approx FPS | Draws | Triangles | Cells |
|---|---:|---:|---:|---:|---:|
{table}

153 cells / {integration['coverage_area_km2']:.6f} km². Total sector payloads {summary['generated_bytes']:,} bytes raw / {summary['compressed_bytes']:,} gzip, loaded by proximity. Low limits residency to four cells and DPR 0.6, no shadows; Medium nine / DPR 1 / cached 1024 shadow map; High up to 25 / DPR 1.5 / 2048 soft shadows. Main world bundle 445.37 kB raw / 106.42 kB gzip; shared Three.js 522.00 kB raw / 133.53 kB gzip, with the Vite size warning retained. Full 12,383,336-byte inferred-profile archive and source GeoJSON are build-time data.

Current resource regression: five cycles × nine locations, covering all four expanded cells and five core locations. Central geometry counts {[x['geometries'] for x in stress['cycles']]}; forced-GC retained heap {min(heaps):.2f}–{max(heaps):.2f} MB. This short window does not prove absence of long-term heap growth. High loaded {stress['high']['resident']} cells / {stress['high']['triangles']:,} triangles; return to Low recovered {stress['recovered']['geometries']} geometry objects. No page/loader failures. Four replacement captures are fresh; 149 unchanged capture payloads retain prior evidence.

Actual production keyboard traversal: {flight['outward_distance_m']:.3f} m into added coverage and back within {flight['final_distance_from_start_m']:.3f} m, one rebase, zero geographic drift. Desktop/mobile viewport, touch, blur and synthetic visibility recovery pass; none is a physical mobile/GPU benchmark. GPU memory is unavailable.

Boundary preprocessing: source scan 385.787 s; merge 5.177 s; nominal four-cell generation 24.233 s; solver 18.111 s; ribbon generation 8.97 s, measured as separate stages. Four replacement payloads 1,113,449 raw / 366,095 gzip bytes. Candidate Medium sample (test-only source substitution) averaged 155.945 ms over 40 frames, 26 draws / 69,251 triangles / six cells. Dense views remain expensive on software WebGL; no speed improvement is claimed.

Optional inferred pilot remains separate/off by default, with 2.22 MB raw optional payload. Historical opt-in draw/heap and source-isolation measurements remain in `data/chennai/validation/inferred-south-01/`; current new-source overlap regression has zero new conflicts across 4,330 fragments. These unverified detections are not accepted footprint coverage.

Evidence: `data/chennai/validation/browser/boundary-halo-01/`, `runtime-mesh-3d.json`, and `data/chennai/expansion/boundary-halo-01/profiles/`. Prior complete reports are in `runtime-history/south-153/`. Next: measured LOD/shadow improvements without hiding source geometry; hardware performance requires an available hardware renderer.
''')
 # Preserve the original candidate seal and display its historical status clearly.
 gallery=W/'expansion/boundary-halo-01';page=gallery/'index.html';body=page.read_text();banner='<p id="integration-status"><strong>Installed in the current explorer.</strong> This gallery preserves the earlier isolated-candidate evidence. Public regression passes; four production captures match these maps and 149 other payloads are unchanged. <a href="integration.json">Integration record</a> · <a href="installed-road-graph.json">Current topology</a> · <a href="/world/coverage.html">Current complete comparison gallery</a>.</p>'
 if 'id="integration-status"' not in body:body=body.replace('<h1>Boundary completion · four-cell evidence</h1>','<h1>Boundary completion · four-cell evidence</h1>'+banner)
 page.write_text(body.replace('Accepted runtime integration is pending.','This candidate was subsequently integrated; see the integration record above.'))
 shutil.copy(V/'boundary-halo-01-integration.json',gallery/'integration.json');shutil.copy(V/'boundary-halo-01-road-graph.json',gallery/'installed-road-graph.json')
 print(json.dumps({k:v for k,v in summary.items() if k not in ['per_sector','height_provenance']},indent=2))
if __name__=='__main__':main()
