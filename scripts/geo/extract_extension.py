"""Acquire an isolated, reproducible southern-band source candidate. Never promote it.
Run from the repository root with .venv/bin/python scripts/geo/extract_extension.py.
Complete intersecting features retain their original OSM coordinates and topology.
"""
import datetime
import hashlib
import json
import time
from pathlib import Path

import osmium
from shapely.geometry import LineString, Point, box, mapping, shape

ROOT = Path(__file__).resolve().parents[2]
SOURCE = ROOT / 'data/chennai/raw/southern-zone.osm.pbf'
OUT = ROOT / 'data/chennai/expansion/south-01/source'
BBOX = [80.18, 12.84, 80.32, 12.90]
DRIVE = {'motorway', 'motorway_link', 'trunk', 'trunk_link', 'primary', 'primary_link',
         'secondary', 'secondary_link', 'tertiary', 'tertiary_link', 'residential',
         'unclassified', 'service', 'living_street'}
LAYERS = ['roads', 'buildings', 'building-parts', 'water', 'waterways', 'coastline',
          'railways', 'parks', 'landmarks', 'boundaries']


def main():
    start = time.monotonic()
    acquisition = json.loads((ROOT / 'data/chennai/master/acquisition.json').read_text())
    with SOURCE.open('rb') as source:
        digest = hashlib.file_digest(source, 'sha256').hexdigest()
    assert digest == acquisition['sha256'], 'Refuse a different source snapshot'
    region = box(*BBOX)
    layers = {k: [] for k in LAYERS}
    errors = []
    invalid = []
    factory = osmium.geom.GeoJSONFactory()

    def add(layer, geometry, tags, osm_id, nodes=None):
        if geometry.is_empty or not geometry.intersects(region):
            return
        if not geometry.is_valid:
            invalid.append({'layer': layer, 'id': osm_id})
        properties = {**tags, 'osm_id': osm_id, 'source': 'OpenStreetMap'}
        if nodes is not None:
            properties['nodes'] = nodes
        layers[layer].append({'type': 'Feature', 'id': osm_id,
                              'properties': properties, 'geometry': mapping(geometry)})

    def overlaps(coords):
        if not coords:
            return False
        xs, ys = zip(*coords)
        return max(xs) >= BBOX[0] and min(xs) <= BBOX[2] and max(ys) >= BBOX[1] and min(ys) <= BBOX[3]

    objects = osmium.FileProcessor(str(SOURCE)).with_locations().with_areas().with_filter(
        osmium.filter.KeyFilter('highway', 'building', 'building:part', 'natural',
                               'waterway', 'railway', 'landuse', 'leisure', 'boundary',
                               'historic', 'tourism', 'amenity', 'place'))
    for obj in objects:
        tags = dict(obj.tags)
        try:
            if obj.is_node():
                if not (BBOX[0] <= obj.location.lon <= BBOX[2] and BBOX[1] <= obj.location.lat <= BBOX[3]):
                    continue
                p = Point(obj.location.lon, obj.location.lat)
                if tags.get('name') and (tags.get('historic') or tags.get('tourism') or
                        tags.get('railway') == 'station' or tags.get('place') or
                        tags.get('amenity') in ['place_of_worship', 'university']):
                    add('landmarks', p, tags, f'n{obj.id}')
            elif obj.is_way():
                layer = ('roads' if tags.get('highway') in DRIVE else
                         'coastline' if tags.get('natural') == 'coastline' else
                         'waterways' if tags.get('waterway') in ['river', 'canal', 'stream', 'drain'] else
                         'railways' if tags.get('railway') in ['rail', 'light_rail', 'subway'] else None)
                if layer:
                    coords = [(n.lon, n.lat) for n in obj.nodes]
                    if len(coords) >= 2 and overlaps(coords):
                        add(layer, LineString(coords), tags, f'w{obj.id}', [n.ref for n in obj.nodes])
            elif obj.is_area():
                selected = []
                if tags.get('building') and tags['building'] != 'no': selected.append('buildings')
                if tags.get('building:part') and tags['building:part'] != 'no': selected.append('building-parts')
                if tags.get('natural') == 'water' or tags.get('waterway') == 'riverbank' or tags.get('landuse') in ['reservoir', 'basin']: selected.append('water')
                if tags.get('leisure') in ['park', 'garden', 'nature_reserve', 'pitch'] or tags.get('landuse') in ['forest', 'grass', 'recreation_ground'] or tags.get('natural') in ['wood', 'scrub', 'beach', 'wetland']: selected.append('parks')
                if tags.get('boundary') == 'administrative': selected.append('boundaries')
                if not selected or not any(overlaps([(n.lon, n.lat) for n in ring]) for ring in obj.outer_rings()):
                    continue
                g = shape(json.loads(factory.create_multipolygon(obj)))
                osm_id = ('w' if obj.from_way() else 'r') + str(obj.orig_id())
                for layer in selected: add(layer, g, tags, osm_id)
                if tags.get('name') and (tags.get('historic') or tags.get('tourism') or tags.get('railway') == 'station' or tags.get('amenity') in ['place_of_worship', 'university'] or tags.get('leisure') == 'stadium'):
                    add('landmarks', g.representative_point(), {**tags, 'footprint_id': osm_id}, osm_id)
        except (RuntimeError, ValueError) as error:
            errors.append({'type': obj.type_str(), 'id': obj.id, 'error': str(error)})
    OUT.mkdir(parents=True, exist_ok=True)
    files = {}
    for layer, features in layers.items():
        # File order is deterministic and geometry is untouched.
        features.sort(key=lambda f: f['id'])
        assert len(features) == len({f['id'] for f in features}), f'Duplicate {layer} IDs'
        path = OUT / f'{layer}.geojson'
        path.write_text(json.dumps({'type': 'FeatureCollection', 'features': features}, separators=(',', ':')))
        files[layer] = {'features': len(features), 'bytes': path.stat().st_size,
                        'sha256': hashlib.sha256(path.read_bytes()).hexdigest()}
    report = {'id': 'south-01', 'status': 'source candidate only; no rendered coverage added',
              'bbox': BBOX, 'crs': 'EPSG:4326', 'projected_crs': 'EPSG:32644',
              'acquired_utc': datetime.datetime.now(datetime.timezone.utc).isoformat(),
              'source_url': acquisition['source'], 'snapshot': acquisition['snapshot'],
              'source_sha256': digest, 'attribution': '© OpenStreetMap contributors',
              'license': 'ODbL-1.0', 'files': files, 'invalid_geometries': invalid,
              'errors': errors, 'processing_seconds': time.monotonic() - start,
              'selection': 'Complete features intersecting the band; do not treat feature overhang as generated coverage.'}
    (OUT / 'acquisition.json').write_text(json.dumps(report, indent=2))
    print(json.dumps(report, indent=2), flush=True)
    assert not errors, 'Extraction errors require review before generation'


if __name__ == '__main__':
    main()
