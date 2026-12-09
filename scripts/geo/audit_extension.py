"""Measure isolated south-01 source coverage and produce north-up references.
These are acquisition evidence, never completed-sector or 3D fidelity scores.
"""
import datetime
import hashlib
import html
import json
import math
import time
from collections import Counter
from pathlib import Path

from PIL import Image, ImageDraw
from pyproj import Transformer
from shapely import make_valid, union_all
from shapely.geometry import box, shape, mapping, LineString
from shapely.ops import transform, polygonize
from shapely.strtree import STRtree

ROOT = Path(__file__).resolve().parents[2]
BASE = ROOT / 'data/chennai/expansion/south-01'
SOURCE = BASE / 'source'
OUT = BASE / 'audit'
PUBLIC = ROOT / 'public/world/expansion/south-01'
P = Transformer.from_crs(4326, 32644, always_xy=True)
I = Transformer.from_crs(32644, 4326, always_xy=True)
SIZE = 2000


def polygons(g):
    if g.geom_type == 'Polygon':
        yield g
    elif hasattr(g, 'geoms'):
        for part in g.geoms:
            yield from polygons(part)


def main():
    if (ROOT/'data/chennai/master/runtime-catalogue.json').exists():
        raise RuntimeError('Historical pre-integration audit: replay at b4944c9 in an isolated checkout; do not overwrite acquisition evidence with integrated source counts.')
    start = time.monotonic()
    OUT.mkdir(parents=True, exist_ok=True)
    PUBLIC.mkdir(parents=True, exist_ok=True)
    acquisition = json.loads((SOURCE / 'acquisition.json').read_text())
    bbox = acquisition['bbox']
    region = transform(P.transform, box(*bbox))
    core = transform(P.transform, box(80.18, 12.90, 80.32, 13.12))
    master = transform(P.transform, shape(json.loads((ROOT / 'data/chennai/master/boundary.geojson').read_text())['features'][0]['geometry']))
    manifest = json.loads((ROOT / 'public/world/manifest.json').read_text())
    existing = {s['id']: s for s in manifest['sectors']}
    features, geometries, indexes = {}, {}, {}
    for layer, record in acquisition['files'].items():
        path = SOURCE / f'{layer}.geojson'
        assert hashlib.sha256(path.read_bytes()).hexdigest() == record['sha256']
        features[layer] = json.loads(path.read_text())['features']
        geometries[layer] = [transform(P.transform, shape(f['geometry'])) for f in features[layer]]
        indexes[layer] = STRtree(geometries[layer])
    seam = transform(P.transform, LineString([(80.18, 12.9), (80.32, 12.9)]))
    shared = {}
    for layer in ['roads', 'buildings', 'building-parts', 'water', 'waterways', 'coastline', 'railways', 'parks']:
        old = {f['id']: f for f in json.loads((ROOT / f'data/chennai/master/{layer}.geojson').read_text())['features']}
        records = []
        for f in features[layer]:
            if f['id'] in old:
                same_geometry = f['geometry'] == old[f['id']]['geometry']
                same_nodes = f['properties'].get('nodes') == old[f['id']]['properties'].get('nodes')
                records.append({'id': f['id'], 'same_geometry': same_geometry, 'same_nodes': same_nodes})
        assert all(r['same_geometry'] and r['same_nodes'] for r in records), f'{layer} snapshot mismatch'
        shared[layer] = records
    crossing = []
    for f, g in zip(features['roads'], geometries['roads']):
        if g.intersects(seam) and g.intersection(region).length > .001 and g.intersection(core).length > .001:
            assert any(r['id'] == f['id'] for r in shared['roads'])
            crossing.append({'id': f['id'], 'name': f['properties'].get('name'),
                             'ref': f['properties'].get('ref'), 'highway': f['properties']['highway'],
                             'intersection': mapping(transform(I.transform, g.intersection(seam)))})
    # Edges are OSM shared-node topology. Geometric crossing alone does not join ways.
    parent = {}
    def find(n):
        parent.setdefault(n, n)
        while parent[n] != n:
            parent[n] = parent[parent[n]]
            n = parent[n]
        return n
    for f, g in zip(features['roads'], geometries['roads']):
        nodes = f['properties']['nodes']
        assert len(nodes) == len(g.coords)
        for a, b, ca, cb in zip(nodes, nodes[1:], g.coords, list(g.coords)[1:]):
            if LineString([ca, cb]).intersection(region).length > 0:
                parent[find(a)] = find(b)
    comps = Counter(find(n) for n in parent)
    coast = union_all([g.intersection(region) for g in geometries['coastline']])
    sea = [g for g in polygonize(union_all([region.boundary, coast], grid_size=.001))
           if g.bounds[2] > region.bounds[2] - 100 and g.representative_point().x > coast.bounds[0]]
    assert sea, 'Coastline must close against the acquisition boundary'
    layers = {k: [make_valid(g) for g in geometries[k]] for k in ['water', 'parks', 'buildings']}
    layers['water'] += sea
    # Reference roads are centreline strokes, not inferred-width meshes.
    layers['roads'] = geometries['roads']
    trees = {k: STRtree(gs) for k, gs in layers.items()}
    colours = {'water': '#83b9bd', 'parks': '#a7bd83', 'roads': '#666e68', 'buildings': '#c99e83'}

    def raster(bounds, clip, res=768):
        im = Image.new('RGB', (res, res), '#f5f1e7')
        left, bottom, right, top = bounds
        sx, sy = res / (right-left), res / (top-bottom)
        def xy(coords): return [((x-left)*sx, (top-y)*sy) for x, y in coords]
        draw = ImageDraw.Draw(im)
        for poly in polygons(clip): draw.polygon(xy(poly.exterior.coords), fill='#e8e1cb')
        for layer, gs in layers.items():
            for index in trees[layer].query(clip, predicate='intersects'):
                g = gs[int(index)].intersection(clip)
                if layer == 'roads':
                    lines = [g] if g.geom_type == 'LineString' else list(getattr(g, 'geoms', []))
                    for line in lines:
                        if line.geom_type == 'LineString': draw.line(xy(line.coords), fill=colours[layer], width=1)
                else:
                    for poly in polygons(g):
                        mask = Image.new('L', (res, res), 0)
                        md = ImageDraw.Draw(mask)
                        md.polygon(xy(poly.exterior.coords), fill=255)
                        for ring in poly.interiors: md.polygon(xy(ring.coords), fill=0)
                        im.paste(colours[layer], mask=mask)
        return im

    cells = []
    for ix in range(math.floor(region.bounds[0]/SIZE), math.floor(region.bounds[2]/SIZE)+1):
        for iy in range(math.floor(region.bounds[1]/SIZE), math.floor(region.bounds[3]/SIZE)+1):
            cell = box(ix*SIZE, iy*SIZE, (ix+1)*SIZE, (iy+1)*SIZE)
            clip = cell.intersection(region)
            if clip.area < .001: continue
            sid = f'utm44-{ix}-{iy}'
            counts = {k: len(indexes[k].query(clip, predicate='intersects')) for k in indexes}
            record = {'id': sid, 'bounds': list(cell.bounds), 'origin': [ix*SIZE, (iy+1)*SIZE],
                      'bbox': list(transform(I.transform, cell).bounds), 'candidate_area_km2': clip.area/1e6,
                      'existing_core_area_km2': existing.get(sid, {}).get('area_km2', 0),
                      'action': 'merge partial cell with retained core' if sid in existing else 'new cell',
                      'source_features': counts, 'status': 'source acquired; no candidate meshes generated'}
            cells.append(record)
            raster(cell.bounds, clip).save(PUBLIC / f'{sid}.png')
            (OUT / f'{sid}-reference.json').write_text(json.dumps({**record, 'source': acquisition['source_url'],
                'snapshot': acquisition['snapshot'], 'source_sha256': acquisition['source_sha256'],
                'rendered_utc': datetime.datetime.now(datetime.timezone.utc).isoformat(),
                'crs': 'EPSG:32644', 'orientation': 'north up', 'raster_size': [768, 768],
                'metres_per_pixel': SIZE/768, 'attribution': acquisition['attribution'],
                'license': acquisition['license'], 'style': 'source footprints/water/parks; 1px road centrelines; exterior acquisition area blank'}, indent=2))
    # Square overview uses a uniform metre/pixel scale, never stretched geographic bounds.
    cx, cy = region.centroid.coords[0]
    span = max(region.bounds[2]-region.bounds[0], region.bounds[3]-region.bounds[1]) + 1000
    overview_bounds = [cx-span/2, cy-span/2, cx+span/2, cy+span/2]
    im = raster(overview_bounds, region, 1024)
    draw = ImageDraw.Draw(im)
    for s in cells:
        l,b,r,t = s['bounds']
        draw.rectangle(((l-overview_bounds[0])/span*1024, (overview_bounds[3]-t)/span*1024,
                        (r-overview_bounds[0])/span*1024, (overview_bounds[3]-b)/span*1024),
                       outline='#276ba1' if s['id'] in existing else '#a75f2c', width=2)
    im.save(PUBLIC/'source-coverage.png')
    routes = []
    for f in json.loads((ROOT/'data/chennai/master/measured-routes.geojson').read_text())['features']:
        routes.append({'name': f['properties']['name'],
                       'length_inside_band_km': transform(P.transform, shape(f['geometry'])).intersection(region).length/1000,
                       'status': 'existing source-tag candidate route, not certified canonical itinerary'})
    byte_ratios = [s['compressedBytes']/s['buildings'] for s in existing.values() if s['buildings'] >= 100]
    road_length = sum(g.intersection(region).length for g in geometries['roads'])/1000
    report = {'id': 'south-01', 'status': 'source acquisition/audit only; current world remains 117 core sectors',
              'bbox': bbox, 'crs': 'EPSG:32644', 'candidate_area_km2': region.area/1e6,
              'candidate_land_estimate_km2': (region.area-union_all(sea).area)/1e6,
              'land_estimate_note': 'acquisition area less polygonized sea; inland water is not subtracted',
              'extent_metres': [region.bounds[2]-region.bounds[0], region.bounds[3]-region.bounds[1]],
              'overlap_with_core_m2': region.intersection(core).area,
              'outside_master_m2': region.difference(master).area,
              'candidate_sector_count': len(cells), 'new_cell_count': sum(s['id'] not in existing for s in cells),
              'merge_cell_count': sum(s['id'] in existing for s in cells),
              'road_centreline_km': road_length, 'routes': routes,
              'features': {k: len(v) for k,v in features.items()},
              'shared_source_features': {k: len(v) for k,v in shared.items()},
              'new_source_ids_relative_to_core': {k: len(features[k])-len(v) for k,v in shared.items()},
              'maximum_buildings_in_candidate_cell': max(s['source_features']['buildings'] for s in cells),
              'maximum_buildings_in_existing_core_cell': max(s['buildings'] for s in existing.values()),
              'shared_feature_geometry_node_mismatches': 0,
              'roads_crossing_core_seam': crossing,
              'road_graph': {'nodes': len(parent), 'components': len(comps), 'component_node_counts': sorted(comps.values(), reverse=True),
                             'note': 'Undirected geometric-band graph; access/direction/turn restrictions not modeled. Boundary-clipped components are not automatically defects.'},
              'source_bytes': sum(v['bytes'] for v in acquisition['files'].values()),
              'source_extraction_seconds': acquisition['processing_seconds'],
              'source_snapshot': acquisition['snapshot'], 'source_sha256': acquisition['source_sha256'],
              'core_manifest_sha256': hashlib.sha256((ROOT/'public/world/manifest.json').read_bytes()).hexdigest(),
              'audit_seconds': time.monotonic()-start,
              'cost': {'current_core_gzip_bytes': manifest['transfer']['gzip_sector_bytes'],
                       'core_gzip_bytes_per_building_range_cells_min100_buildings': [min(byte_ratios), max(byte_ratios)],
                       'candidate_runtime_bytes': None, 'candidate_gpu_bytes': None, 'candidate_fps': None,
                       'note': 'Source bytes and feature density measured. No prediction from core density substitutes for candidate mesh generation, compression and browser measurements. Streaming limits stay 4/9/25.'},
              'overview': {'bounds': overview_bounds, 'metres_per_pixel': span/1024, 'orientation': 'north up', 'raster_size': [1024,1024]},
              'cells': cells, 'invalid_source_geometries': acquisition['invalid_geometries'],
              'promotion_gates': ['merge original source by ID with identical shared geometry and node sequences',
                'generate isolated cells; preserve retained core coverage and clipped sea boundary',
                'recompute road profiles and terrain with neighboring source context',
                'compare actual meshes, matched reference maps and horizontal/vertical seams',
                'measure payloads, rendering, streaming and disposal before atomic promotion']}
    assert report['overlap_with_core_m2'] < .001
    assert report['outside_master_m2'] < 1
    assert abs(sum(s['candidate_area_km2'] for s in cells)-region.area/1e6) < 1e-8
    (OUT/'metrics.json').write_text(json.dumps(report, indent=2))
    (OUT/'shared-features.json').write_text(json.dumps(shared, indent=2))
    (PUBLIC/'metrics.json').write_text(json.dumps(report, indent=2))
    candidate_link='<p><a href="candidate/coverage.html">Isolated candidate comparisons (not promoted) ↗</a></p>' if (PUBLIC/'candidate/coverage.html').exists() else ''
    profile_link='<p><a href="profiles/coverage.html">Continuous-profile comparisons (integration pending) ↗</a></p>' if (PUBLIC/'profiles/coverage.html').exists() else ''
    links=''.join(f'<article><h2>{s["id"]}</h2><p>{s["action"]} · {s["candidate_area_km2"]:.3f} km² candidate coverage</p><img loading="lazy" src="{s["id"]}.png" alt="North-up source reference for {s["id"]}"></article>' for s in cells)
    (PUBLIC/'index.html').write_text(f'''<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><link rel="icon" href="data:,"><title>Southern extension source audit</title><style>body{{max-width:1100px;margin:2rem auto;padding:0 1rem;background:#f5f1e7;color:#263e39;font:16px system-ui}}img{{max-width:100%;height:auto}}section{{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(100%,300px),1fr));gap:20px}}h2{{font-size:18px}}a{{color:#12574c}}</style><h1>Southern extension · source audit</h1>{profile_link}{candidate_link}<p>Source acquired, not reconstructed. The explorable world still contains 117 core sectors.</p><p>{region.area/1e6:.3f} km² · {len(cells)} candidate cells · {report['merge_cell_count']} existing edge cells need a merge · {road_length:.3f} km of mapped road centrelines.</p><p>Blue borders: existing partial core cells. Brown: new loading cells. Road strokes are source centrelines, not road widths. All maps are north-up; each cell image spans exactly 2 km at 768 pixels. These are references, not 3D comparisons.</p><p>© OpenStreetMap contributors · ODbL · snapshot {html.escape(acquisition['snapshot'])}. <a href="metrics.json">Measured source report</a> · <a href="../../../world.html">Explorer</a></p><img src="source-coverage.png" alt="Candidate source coverage with existing and new loading cells"><section>{links}</section></html>''')
    print(json.dumps({k:v for k,v in report.items() if k not in ['cells','roads_crossing_core_seam','road_graph']}, indent=2))


if __name__ == '__main__':
    main()
