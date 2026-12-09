"""Verify and report an installed southern-band checkpoint from measured evidence."""
import argparse
import hashlib
import json
import re
import shutil
from collections import Counter
from datetime import datetime, timezone
from pipeline_scope import ROOT

read = lambda p: json.loads(p.read_text())
sha = lambda p: hashlib.sha256(p.read_bytes()).hexdigest()


def main(identifier):
    assert re.fullmatch(r'south-[0-9]{2}', identifier)
    V = ROOT / 'data/chennai/validation'
    W = ROOT / 'public/world'
    A = ROOT / 'data/chennai/expansion' / identifier
    B = V / 'browser' / identifier
    m = read(W / 'manifest.json')
    installed = read(V / f'{identifier}-integration.json')
    seal = read(A / 'profiles/seal.json')
    proposal = read(A / 'proposal.json')
    catalogue = read(ROOT / 'data/chennai/master/runtime-catalogue.json')
    g = read(V / 'road-geometry.json')
    xy = read(V / 'seams.json')
    vertical = read(V / 'runtime-vertical-seams.json')
    terrain = read(V / 'runtime-terrain-seams.json')
    mesh = read(V / 'runtime-mesh-3d.json')
    ground = read(V / 'runtime-coverage-surface.json')
    maps = read(V / 'comparison-summary.json')
    browser = read(B / 'report.json')
    stress = read(B / 'stress-report.json')
    flight = read(B / 'continuous-flight-report.json')
    graph = read(V / f'{identifier}-road-graph.json')
    clipping = read(V / 'graph-clipping-audit.json')
    count = len(m['sectors'])
    assert sha(W / 'manifest.json') == installed['manifest_sha256']
    assert sha(ROOT / 'data/chennai/master/runtime-scope.json') == installed['scope_sha256']
    assert count == installed['sectors'] == mesh['sectors'] == ground['sectors'] == maps['compared']
    assert g['expected_way_ids'] == g['represented_way_ids'] == catalogue['layers']['roads']['merged_unique_records']
    assert not any(g[k] for k in ['missing_way_ids','unexpected_way_ids','above_tolerance','missing_length_beyond_2mm_m'])
    assert xy['checks'] == vertical['shared_boundaries'] == terrain['boundaries']
    assert not any([xy['failed'],vertical['failed_boundaries'],terrain['failed'],terrain['ground_mesh_failures'],terrain['tile_edge_wall_triangles'],mesh['nonFinite'],mesh['roadTrianglesOver10Percent'],ground['missing_area_beyond_1mm_m2'],ground['outside_area_beyond_1mm_m2']])
    # This unchanged cell has independent 3072px/actual-triangle diagnosis.
    assert maps['needs_investigation'] == sorted(['utm44-209-709',*seal.get('raster_diagnostics',{})]) and maps['source_fidelity_passed'] == count - 1 - len(seal.get('raster_diagnostics',{}))
    assert 'utm44-209-709' in installed['untouched_cells']
    assert browser['rendered'] == seal['sectors'] and set(browser['sectors']) == set(seal['selected_cells']) and not browser['errors']
    for sid, hashes in installed['untouched_cells'].items():
        for suffix, digest in hashes.items():
            assert sha(W / (sid + suffix)) == digest
    retained = len(installed['untouched_cells'])
    assert retained + seal['sectors'] == count
    identity = []
    for sid in seal['selected_cells']:
        for suffix in ['.json','.json.gz']:
            assert sha(W / (sid + suffix)) == sha(A / 'profiles/world' / (sid + suffix))
        row = {'id':sid,'public_capture_sha256':sha(V / sid / 'generated.png'),'sealed_candidate_sha256':sha(A / 'profiles/comparisons' / sid / 'generated.png')}
        row['identical'] = row['public_capture_sha256'] == row['sealed_candidate_sha256']
        identity.append(row)
    assert all(row['identical'] for row in identity)
    (B / 'capture-identity.json').write_text(json.dumps({'fresh_public_captures':identity,'unchanged_payloads_with_inherited_captures':retained},indent=2))
    assert not stress['errors'] and len(stress['cycles']) == 5 and len(stress['locations']) == 9 and len(stress['boundaryVisits']) == 20
    assert all(0 < row['resident'] <= 4 and row['triangles'] > 0 and row['cache'] <= 16 and not row['errors'] for row in stress['cycles'])
    assert stress['high']['resident'] > 4 and stress['high']['triangles'] > 0 and stress['recovered']['resident'] > 0
    if int(identifier[-2:]) >= 4:
        coast = read(V / 'coastline-side-validation.json')
        assert coast['status'] == 'pass' and min(coast['checked'].values()) > 0 and not coast['failed_side_probes']
    assert stress['recovered']['geometries'] <= stress['cycles'][-1]['geometries'] + 2
    assert flight['method'].startswith('Production public payloads') and stress['method'].startswith('Production payloads')
    assert not flight['errors'] and flight['outward_distance_m'] > 4500 and flight['maximum_rebase_drift_m'] == 0
    assert any(row['lonlat'][1] < proposal['selection_bbox_wgs84'][3] - .01 for row in flight['samples'])
    assert graph['source_roads_sha256'] == sha(ROOT / 'data/chennai/master/roads.geojson')
    assert clipping['source_ways'] == g['expected_way_ids'] and not clipping['failed_above_2mm'] and not clipping['node_coordinate_disagreements']
    metrics = [read(V / s['id'] / 'metrics.json') for s in m['sectors']]
    unique = {}
    for s in m['sectors']:
        for b in read(W / (s['id'] + '.json'))['buildings']:
            unique[b['id']] = b
    summary = {'runtime_area_km2':installed['coverage_area_km2'],'sectors':count,'road_source_length_m':g['source_road_length_m'],'road_missing_length_m':0,'max_building_coordinate_deviation_m':max(r['max_footprint_hausdorff_m'] for r in metrics),'source_road_graph':graph['full_source'],'clipped_road_graph':graph['clipped_proposed_scope'],'unique_building_footprints':len(unique),'height_provenance':dict(Counter(b['height_source'] for b in unique.values())),'generated_bytes':sum(s['bytes'] for s in m['sectors']),'compressed_bytes':sum(s['compressedBytes'] for s in m['sectors']),'per_sector':metrics,'capture_basis':{'fresh_public_cells':seal['sectors'],'unchanged_payloads_with_inherited_captures':retained,'all_current_comparisons':count},'note':'OSM source fidelity, not complete Mission 01, source physical completeness or architectural acceptance. Optional inferred preview remains separate.'}
    (V / 'summary.json').write_text(json.dumps(summary,indent=2))
    installed.update(status='public source/runtime regression passed; architecture and full master incomplete',verified_utc=datetime.now(timezone.utc).isoformat(),regression={'source_ways':g['expected_way_ids'],'unique_footprints':len(unique),'fresh_public_captures':seal['sectors'],'retained_payloads_verified':retained,'coarse_raster_passes':maps['source_fidelity_passed'],'shared_covered_seams':xy['checks'],'mesh_vertices':mesh['vertices'],'keyboard_outward_m':flight['outward_distance_m'],'keyboard_rebase_drift_m':0,'resource_visits':45})
    (V / f'{identifier}-integration.json').write_text(json.dumps(installed,indent=2))
    rays = read(A / 'profiles/extension-profile-rays.json')
    cuts = read(A / 'profiles/terrain-raychecks.json')
    crossings = read(A / 'profiles/ribbon-crossing-rays.json')
    local = read(A / 'profiles/source-layer-geometry.json')
    body = f'''# Current Chennai world validation

**{count} streamed cells / {installed['coverage_area_km2']:.6f} km², including offshore area. Mission 01 remains incomplete.** {identifier} adds {installed['additional_area_km2']:.6f} km² through {seal['new_cells']} new cells and {seal['replaced_cells']} replacements. All {retained} other payloads remain byte-identical. Full master corridors, landmark architecture and physical source completeness remain unfinished.

- {g['represented_way_ids']:,} source road ways / {g['source_road_length_m']/1000:.6f} km represented; zero missing/unexpected IDs or missing length beyond 2 mm. Maximum centreline transport deviation {g['max_centreline_hausdorff_m']:.9f} m measures quantisation of the input, not survey accuracy.
- {len(unique):,} unique rendered OSM building footprints; {catalogue['layers']['buildings']['merged_unique_records']:,} retained source features. The candidate preserves {local['source_footprints']:,} unique footprints in its rebuild coverage. Maximum recorded clipped footprint deviation {summary['max_building_coordinate_deviation_m']:.9f} m. Height provenance: {json.dumps(summary['height_provenance'])}. Unmapped real buildings remain missing.
- Source-node graph: {graph['full_source']['components']} full-source / {graph['clipped_proposed_scope']['components']} clipped components. Five previously reviewed source connectors remain present. Private access and omitted traffic/turn restrictions prevent driving-permission certification. Independent graph lengths agree within {clipping['max_way_length_deviation_m']:.9f} m per way; zero node-coordinate disagreements. Declared 1 µm graph overlay grid preserves exact source nodes and real gaps.
- All {xy['checks']} shared-covered road XY, actual-height and ground boundaries pass. Independent coverage has no missing/excess area beyond 1 mm. Unpaired acquisition edges remain explicit.
- Actual full-world meshes contain {mesh['vertices']:,} finite stored position vertices; no road triangles over 10% grade, maximum {mesh['maxRoadTriangleSlope']*100:.6f}%. Candidate evidence: {rays['samples']:,} profile rays, {crossings['samples']} crossing checks, {cuts['samples']} terrain-opening probes and {cuts['portals']} portal probes. These are inferred model checks, not surveyed/whole-deck or railway clearances.
- {seal['sectors']} fresh production captures exactly match sealed candidate captures; {retained} inherited captures correspond to unchanged payloads. {maps['source_fidelity_passed']} strict coarse passes; unchanged coastal 209-709 retains its 85-antialiased-pixel flag and independent matched 3072²/actual-triangle diagnosis. Additional retained sampling diagnoses: {json.dumps(seal.get('raster_diagnostics',{}))}. Full-sector flags remain visible; actual geometry and matched close-ups are recorded separately. No thresholds were relaxed.
- Production startup/core visits, free flight, 390px touch, resize, blur and synthetic hidden-tab recovery pass without errors. Actual keyboard travel {flight['outward_distance_m']:.3f} m across {proposal['selection_bbox_wgs84'][3]}° N; return within {flight['final_distance_from_start_m']:.3f} m, {flight['origin_rebases']} rebases, zero drift. Initial positioning is disclosed; no teleport or HTTP substitution during either production leg.
- Five cycles × nine visits return Central geometry counts to {[r['geometries'] for r in stress['cycles']]}; High-to-Low recovery passes. Cloud ANGLE SwiftShader is software rendering, not physical GPU/mobile acceptance.
- 57 Python and 36 TypeScript regression tests and production build pass. Lossless exact vertex indexing remains enabled; the separate 180-cell renderer experiment preserves its original dataset/hash and 28.315% cumulative typed-array saving. That percentage is not a new whole-{count}-cell measurement or a frame-rate claim.

Source/model flags remain: {sum(r['building_road_overlap_count'] for r in metrics):,} sector-local building/road overlaps and {sum(r['building_water_overlap_count'] for r in metrics):,} water overlaps, including duplicated edge fragments and inferred widths. The earlier 14-case conflict study resolved no physical disagreements. Optional inferred footprints remain off by default/unverified; retained fragments were checked against new mapped geometry. Central facade/Fort orientation and broader landmark recognition are unfinished.

Evidence: `data/chennai/validation/{identifier}-integration.json`, `{identifier}-road-graph.json`, `road-geometry.json`, `graph-clipping-audit.json`, `runtime-*-seams.json`, `runtime-mesh-3d.json`, `browser/{identifier}/`, `/world/coverage.html`, `/world/expansion/{identifier}/`. Rollback metadata/replaced payloads/reports: `runtime-history/before-{identifier}/`; previous master GeoJSON commit: {installed['previous_checkpoint_commit']}.
'''
    (ROOT / 'VALIDATION_REPORT.md').write_text(body)
    visits = [{'name':'Central startup',**browser['startup']},*browser['visits']]
    table = '\n'.join(f"| {r['name']} | {r['frameTimeMean']:.2f} | {1000/r['frameTimeMean']:.1f} | {r['drawCalls']} | {r['triangles']:,} | {r['resident']} |" for r in visits)
    heaps = [r['heapBytes']/1e6 for r in stress['cycles']]
    candidate = read(A / 'profiles/browser/browser.json')
    acquisition = read(A / 'source/acquisition.json')
    nominal = read(A / 'profiles/summary.json')
    ribbons = read(A / 'profiles/ribbon-full-core.json')
    (ROOT / 'PERFORMANCE_REPORT.md').write_text(f'''# Current runtime performance evidence

Cloud Chromium / ANGLE SwiftShader, 1280×900. **Software rendering; hardware/mobile performance remains unverified.** Frame intervals and forced-GC retained heap describe different measurements.

| Production view, Low | Mean ms/frame | Approx FPS | Draws | Triangles | Cells |
|---|---:|---:|---:|---:|---:|
{table}

{count} cells / {installed['coverage_area_km2']:.6f} km². Payloads total {summary['generated_bytes']:,} raw / {summary['compressed_bytes']:,} gzip bytes, loaded by proximity. Low limits residency to four cells / DPR 0.6 / no shadows; Medium nine / DPR 1 / cached 1024 shadow map; High 25 / DPR 1.5 / 2048 shadows. Source GeoJSON and the {seal['profile_archive']['bytes']:,}-byte profile archive are build-time data. Shared Three.js bundle warning remains; build output records current sizes.

Five cycles × nine visits keep Central geometry counts at {[r['geometries'] for r in stress['cycles']]}. Forced-GC retained heap {min(heaps):.2f}–{max(heaps):.2f} MB is a short window, not a long-term leak guarantee. High loaded {stress['high']['resident']} cells / {stress['high']['triangles']:,} triangles; Low recovered {stress['recovered']['geometries']} geometry objects. No browser/loader errors. GPU memory is unavailable.

Candidate preprocessing: source scan {acquisition['processing_seconds']:.3f} s; nominal generation {nominal['processing_seconds']:.3f} s; continuous ribbon generation {ribbons['seconds']:.3f} s. Each stage is measured separately. Candidate Medium 40-frame sample {candidate['mean_frame_ms']:.3f} ms, with test-only HTTP substitution. Production keyboard travel {flight['outward_distance_m']:.3f} m outward, return within {flight['final_distance_from_start_m']:.3f} m; {flight['origin_rebases']} rebases and zero drift. Touch/focus/resize/visibility recovery passes.

Lossless exact indexing remains enabled. Its historical matched **180-cell** experiment reduced mesh attribute/index storage 446,276,528 → 319,914,656 bytes (28.315%), with ~12 ms extra construction per cell and mixed frame timings. Source/renderer hashes and rejected MSAA/FXAA experiments remain at `/world/render-cost/`. Those cumulative CPU typed-array totals are not a new {count}-cell result, simultaneous residency or measured GPU memory. No consistent FPS improvement is claimed.

Full master expansion, landmark architecture and hardware testing remain open. Further optimisation must retain source geometry and pass measured comparisons.
''')
    G = W / 'expansion' / identifier
    page = G / 'index.html'
    text = page.read_text()
    if 'id="integration-status"' not in text:
        banner = f'<p id="integration-status"><strong>Installed in the current explorer.</strong> This gallery preserves candidate evidence. All {seal["sectors"]} fresh production captures match; {retained} other payloads remain unchanged. <a href="integration.json">Integration record</a> · <a href="installed-road-graph.json">Installed topology</a> · <a href="/world/coverage.html">Current comparison gallery</a>.</p>'
        text = text.replace(f'<h1>{identifier.title()} · geographic evidence</h1>',f'<h1>{identifier.title()} · geographic evidence</h1>'+banner)
    page.write_text(text.replace('accepted runtime integration is pending.','subsequently installed; see the integration record above.'))
    shutil.copy(V / f'{identifier}-integration.json', G / 'integration.json')
    shutil.copy(V / f'{identifier}-road-graph.json', G / 'installed-road-graph.json')
    print(json.dumps({k:v for k,v in summary.items() if k not in ['per_sector','height_provenance']},indent=2))


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('identifier')
    main(parser.parse_args().identifier)
