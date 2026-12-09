"""Independent source polygon, retained-core coverage and seam checks for south-01.
Nominal vertical layers remain unaccepted even when XY/footprint checks pass.
"""
import json
from collections import defaultdict
from pathlib import Path
from shapely.geometry import shape, box, Polygon, LineString
from shapely.ops import transform, unary_union
from shapely.strtree import STRtree
from pipeline_scope import ROOT, PROJECT

E=ROOT/'data/chennai/experiments/south-01'
O=ROOT/'data/chennai/expansion/south-01/candidate'
O.mkdir(parents=True,exist_ok=True)
manifest=json.loads((E/'world/manifest.json').read_text())
config=json.loads((E/'config.json').read_text())
scope=shape(json.loads((E/'scope-projected.json').read_text()))
coverage=scope.intersection(unary_union([box(*s['bounds']) for s in manifest['sectors']]))
core=transform(PROJECT.transform,box(80.18,12.9,80.32,13.12))

def polygon(rings,origin):
    ox,oy=origin
    return Polygon([(ox+x,oy-z) for x,z in rings[0]], [[(ox+x,oy-z) for x,z in ring] for ring in rings[1:]])

def data_polygons(data,key,kind=None):
    return [(x,polygon(x['rings'],data['origin'])) for x in data.get(key,[]) if kind is None or x.get('kind')==kind]

rebuilt=defaultdict(list)
ground=[]
retained=[]
all_data={s['id']:json.loads((E/'world'/f'{s["id"]}.json').read_text()) for s in manifest['sectors']}
for sid,data in all_data.items():
    for item,g in data_polygons(data,'buildings'):rebuilt[item['id']].append(g)
    actual=unary_union([polygon(r,data['origin']) for r in data['coverage']]);ground.append(actual)
    old_path=ROOT/'public/world'/f'{sid}.json'
    if not old_path.exists():continue
    old=json.loads(old_path.read_text())
    expected=unary_union([polygon(r,old['origin']) for r in old['coverage']])
    old_buildings=dict((item['id'],g) for item,g in data_polygons(old,'buildings'))
    new_buildings=dict((item['id'],g) for item,g in data_polygons(data,'buildings'))
    lost_ids=sorted(set(old_buildings)-set(new_buildings))
    missing=max((g.difference(new_buildings[id].buffer(.002)).area for id,g in old_buildings.items() if id in new_buildings),default=0)
    retained.append({'id':sid,'missing_core_ground_beyond_2mm_m2':expected.difference(actual.buffer(.002)).area,
                     'missing_building_ids':lost_ids,'max_missing_core_building_beyond_2mm_m2':missing})
    assert not lost_ids and missing<.001 and retained[-1]['missing_core_ground_beyond_2mm_m2']<.001
source=json.loads((E/'source/buildings.geojson').read_text())['features']
expected=set();missing=[];maxdev=0;max_missing_area=0
for f in source:
    g=transform(PROJECT.transform,shape(f['geometry']))
    if not g.intersects(coverage):continue
    g=g.intersection(coverage)
    if g.area<1e-9:continue
    expected.add(f['id'])
    if f['id'] not in rebuilt:missing.append(f['id']);continue
    actual=unary_union(rebuilt[f['id']]);maxdev=max(maxdev,g.hausdorff_distance(actual))
    max_missing_area=max(max_missing_area,g.difference(actual.buffer(.002)).area)
assert not missing and not (set(rebuilt)-expected) and maxdev<=.002 and max_missing_area<.001
actual_ground=unary_union(ground)
assert coverage.difference(actual_ground.buffer(.002)).area<.001
assert actual_ground.difference(coverage.buffer(.002)).area<.001
# Northern edges join retained row 714. Compare XY road surfaces only, never imply
# that nominal candidate heights agree with accepted inferred road profiles.
seams=[]
for sid,data in all_data.items():
    ix,iy=map(int,sid.split('-')[1:])
    if iy!=713:continue
    neighbor=ROOT/'public/world'/f'utm44-{ix}-{iy+1}.json'
    if not neighbor.exists():continue
    old=json.loads(neighbor.read_text())
    ox,oy=data['origin'];edge=LineString([(ox,oy),(ox+2000,oy)])
    a=unary_union([g for _,g in data_polygons(data,'surfaces','roads')]).intersection(edge)
    b=unary_union([g for _,g in data_polygons(old,'surfaces','roads')]).intersection(edge)
    unmatched=a.difference(b.buffer(.002)).length+b.difference(a.buffer(.002)).length
    seams.append({'candidate':sid,'retained':old['id'],'unmatched_road_surface_m':unmatched})
    assert unmatched<.02
# Independently compare retained line coordinates and mapped water/park polygons.
layer_checks={}
for layer in ['coastline','waterways','railways']:
    rendered=defaultdict(list)
    for data in all_data.values():
        ox,oy=data['origin']
        for line in data['lines']:
            if line['kind']==layer:
                rendered[line['id']].append(LineString([(ox+x,oy-z) for x,z in line['points']]))
    expected_ids=set();max_deviation=0;missing_length=0
    for f in json.loads((E/'source'/f'{layer}.geojson').read_text())['features']:
        g=transform(PROJECT.transform,shape(f['geometry'])).intersection(coverage)
        if g.length<.001:continue
        expected_ids.add(f['id']);assert f['id'] in rendered,(layer,f['id'])
        actual=unary_union(rendered[f['id']]);max_deviation=max(max_deviation,g.hausdorff_distance(actual))
        missing_length+=g.difference(actual.buffer(.002)).length
    assert not set(rendered)-expected_ids and max_deviation<.002 and missing_length<.001
    layer_checks[layer]={'source_ids':len(expected_ids),'rendered_ids':len(rendered),
                         'max_coordinate_deviation_m':max_deviation,'missing_length_beyond_2mm_m':missing_length}
def polygon_parts(g):
    if g.geom_type=='Polygon':return [g]
    return [p for child in getattr(g,'geoms',[]) for p in polygon_parts(child)]
for layer in ['water','parks']:
    rendered=defaultdict(list)
    for data in all_data.values():
        for item,g in data_polygons(data,'surfaces',layer):
            if not item['id'].startswith('sea-'):rendered[item['id']].append(g)
    expected_ids=set();max_deviation=0;missing_area=0;discarded_area=0
    # Match the documented 0.05 m² fragment cutoff per sector, while recording it.
    source=json.loads((E/'source'/f'{layer}.geojson').read_text())['features']
    for f in source:
        g=transform(PROJECT.transform,shape(f['geometry']))
        fragments=[]
        for data in all_data.values():
            cell=box(*data['bounds']).intersection(scope)
            if not g.intersects(cell):continue
            for part in polygon_parts(g.intersection(cell)):
                if part.area<.05:discarded_area+=part.area
                else:fragments.append(part)
        if not fragments:continue
        expected_ids.add(f['id']);assert f['id'] in rendered,(layer,f['id'])
        expected_geometry=unary_union(fragments);actual=unary_union(rendered[f['id']])
        max_deviation=max(max_deviation,expected_geometry.hausdorff_distance(actual))
        missing_area+=expected_geometry.difference(actual.buffer(.002)).area
    assert not set(rendered)-expected_ids and max_deviation<.002 and missing_area<.001
    layer_checks[layer]={'source_ids':len(expected_ids),'rendered_ids':len(rendered),
                        'max_boundary_deviation_m':max_deviation,'missing_area_beyond_2mm_m2':missing_area,
                        'sub_0_05_m2_sector_fragments_omitted_m2':discarded_area,
                        'note':'Mapped source polygons; derived sea separately depends on validated source coastline and scope closure.'}
report={'status':'XY source-fidelity candidate; vertical profiles/terrain not accepted',
        'selected_area_km2':coverage.area/1e6,'full_acquired_scope_area_km2':scope.area/1e6,
        'source_footprints':len(expected),'represented_unique_footprints':len(rebuilt),
        'missing_footprints':missing,'unexpected_footprints':sorted(set(rebuilt)-expected),
        'max_footprint_deviation_m':maxdev,'max_missing_footprint_beyond_2mm_m2':max_missing_area,
        'ground_missing_beyond_2mm_m2':coverage.difference(actual_ground.buffer(.002)).area,
        'ground_excess_beyond_2mm_m2':actual_ground.difference(coverage.buffer(.002)).area,
        'retained_core_cells':retained,'candidate_to_retained_xy_seams':seams,
        'source_layers':layer_checks,'vertical_seams_checked':False,'scope':'Source XY preservation, not real-world building completeness or surveyed heights.'}
(O/'geometry.json').write_text(json.dumps(report,indent=2))
print(json.dumps({k:v for k,v in report.items() if k not in ['retained_core_cells','candidate_to_retained_xy_seams']},indent=2))
