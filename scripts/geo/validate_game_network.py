"""Independently compare generated navigation to pinned road profiles (not imagery)."""
import gzip, hashlib, json
from pathlib import Path
from shapely.geometry import LineString, Point, shape
from shapely.ops import transform
from shapely.strtree import STRtree
from pipeline_scope import ROOT, PROJECT
from parameters import length
master = ROOT / 'data/chennai/master'
network_path = ROOT / 'public/world/gameplay/network.json'
n = json.loads(network_path.read_text())
source = json.load(gzip.open(master / 'road-profiles.json.gz'))
assert source['source_roads_sha256'] == hashlib.sha256((master / 'roads.geojson').read_bytes()).hexdigest()
roads = {r['tags']['osm_id']: r for r in source['roads']}
lines = {sid: LineString(r['xy']) for sid, r in roads.items()}
points = [(n['origin'][0]+x, n['origin'][1]-z) for x,z in n['nodes']]
max_deviation = 0
violations = []
for a,b,w,d in n['edges']:
    way = n['ways'][w]; r = roads[way['id']]; tags = r['tags']
    # Endpoint + midpoint samples detect unintended chord connections; subdivision is straight per source segment.
    samples = [points[a],points[b],tuple((x+y)/2 for x,y in zip(points[a],points[b]))]
    deviation = max(lines[way['id']].distance(Point(p)) for p in samples)
    max_deviation = max(max_deviation,deviation)
    expected = -1 if tags.get('oneway') == '-1' else 1 if tags.get('oneway') in ['yes','1','true'] or tags.get('junction')=='roundabout' and tags.get('oneway')!='no' else 0
    if deviation>.002 or d!=expected or any(tags.get(k) in ['no','private','agricultural','forestry'] for k in ['access','vehicle','motor_vehicle','motorcar']): violations.append([a,b,way['id'],deviation])
buildings = []
scope = shape(json.loads((ROOT/'data/chennai/focus/central-neighbourhoods/boundary-projected.geojson').read_text())['geometry'])
for f in json.loads((master/'buildings.geojson').read_text())['features']:
    tags=f['properties']
    if tags.get('building')=='roof' or length(tags.get('min_height','0'),0)>3: continue
    g=transform(PROJECT.transform,shape(f['geometry']))
    if g.intersects(scope): buildings.append(g)
tree=STRtree(buildings)
clearances=[]
for stop in n['stops']:
    p=Point(points[stop['node']]); nearby=tree.query(p.buffer(50))
    clearances.append(min((p.distance(buildings[int(i)]) for i in nearby),default=50))
report={'method':'Independent navigation-to-pinned-source endpoint and midpoint distance, direction/access tag checks, stop-to-source-footprint clearance. Connectivity is tested in TypeScript. This measures preservation of source data, not survey accuracy or universal vehicle turn feasibility.', 'network_sha256':hashlib.sha256(network_path.read_bytes()).hexdigest(),'edges_checked':len(n['edges']),'max_source_line_sample_deviation_m':max_deviation,'source_line_tolerance_m':.002,'edge_violations':violations,'stops_checked':len(clearances),'minimum_stop_footprint_clearance_m':min(clearances),'stop_clearance_tolerance_m':1.998}
(ROOT/'data/chennai/gameplay/provenance-validation.json').write_text(json.dumps(report,indent=2))
assert not violations
assert min(clearances)>=1.998
print(json.dumps(report,indent=2))
