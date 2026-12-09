"""Merge source identities into an isolated generator input, without public writes."""
import hashlib
import json
from pathlib import Path
from shapely.geometry import box, mapping
from shapely.ops import transform, unary_union
from pipeline_scope import ROOT, PROJECT

M = ROOT/'data/chennai/master'
A = ROOT/'data/chennai/expansion/south-01'
E = ROOT/'data/chennai/experiments/south-01'
S = E/'source'
S.mkdir(parents=True, exist_ok=True)
audit = json.loads((A/'audit/metrics.json').read_text())
acquisition = json.loads((A/'source/acquisition.json').read_text())
assert hashlib.sha256((ROOT/'public/world/manifest.json').read_bytes()).hexdigest() == audit['core_manifest_sha256']
report = {}
for layer, meta in acquisition['files'].items():
    candidate_path = A/'source'/f'{layer}.geojson'
    assert hashlib.sha256(candidate_path.read_bytes()).hexdigest() == meta['sha256']
    original = json.loads((M/f'{layer}.geojson').read_text())['features']
    merged = {f['id']: f for f in original}
    new = shared = 0
    for feature in json.loads(candidate_path.read_text())['features']:
        old = merged.get(feature['id'])
        if old:
            # Properties may contain extra provenance annotations in older extraction.
            assert old['geometry'] == feature['geometry'], (layer, feature['id'])
            assert old['properties'].get('nodes') == feature['properties'].get('nodes')
            shared += 1
        else:
            merged[feature['id']] = feature
            new += 1
    output = S/f'{layer}.geojson'
    output.write_text(json.dumps({'type':'FeatureCollection','features':list(merged.values())}, separators=(',',':')))
    report[layer] = {'core_records':len(original), 'merged_unique_records':len(merged),
                     'added_ids':new, 'shared_ids':shared,
                     'merged_sha256':hashlib.sha256(output.read_bytes()).hexdigest()}
# Transform each original acquisition polygon separately. Preserve the shared edge
# and all original boundary vertices rather than projecting a simplified rectangle.
core = transform(PROJECT.transform, box(80.18,12.9,80.32,13.12))
band = transform(PROJECT.transform, box(*acquisition['bbox']))
scope = unary_union([core,band])
assert core.difference(scope).area < .000001
(E/'scope-projected.json').write_text(json.dumps(mapping(scope)))
config = {'id':'south-01', 'crs':'EPSG:32644', 'source':str(S.relative_to(ROOT)),
          'output':str((E/'world').relative_to(ROOT)),
          'validation':str((E/'validation').relative_to(ROOT)),
          'scope':str((E/'scope-projected.json').relative_to(ROOT)),
          'bbox':[80.18,12.84,80.32,13.12], 'acquired':acquisition['acquired_utc'],
          'snapshot':acquisition['snapshot'], 'source_sha256':acquisition['source_sha256'], 'selected':[c['id'] for c in audit['cells']]}
(E/'config.json').write_text(json.dumps(config, indent=2))
(A/'audit/source-merge.json').write_text(json.dumps({'status':'isolated generator input only',
    'layers':report, 'scope_area_km2':scope.area/1e6, 'core_area_removed_m2':core.difference(scope).area,
    'source_snapshot':acquisition['snapshot'], 'config':config}, indent=2))
print(json.dumps(report, indent=2))
