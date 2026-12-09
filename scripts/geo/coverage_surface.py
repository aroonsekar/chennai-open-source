"""Clip the visual ground to the same acquisition envelope as source features.
No terrain/elevation inference. Flat validation keeps its neutral square background.
"""
import json,os
from pathlib import Path
from pyproj import Transformer
from shapely.geometry import box, Polygon
from shapely.ops import transform, unary_union
from pipeline_scope import settings
from sector_edges import cell_coverage
CONFIG=settings();R=Path(__file__).resolve().parents[2]; O=CONFIG['output'];CHECK_ONLY=os.environ.get('WORLD_COVERAGE_CHECK')=='1'
P=Transformer.from_crs(4326,32644,always_xy=True)
core=CONFIG['scope']
manifest=json.load(open(O/'manifest.json')); polygons=[]; rows=[]
for sector in manifest['sectors']:
 path=O/(sector['id']+'.json');data=json.load(open(path));ox,oy=data['origin'];target=cell_coverage(core,data['bounds'])
 parts=[target] if target.geom_type=='Polygon' else list(target.geoms)
 if not CHECK_ONLY:data['coverage']=[[[[round(x-ox,3),round(oy-y,3)] for x,y in ring.coords] for ring in [poly.exterior,*poly.interiors]] for poly in parts]
 actual=unary_union([Polygon([(ox+x,oy-z) for x,z in rings[0]], [[(ox+x,oy-z) for x,z in ring] for ring in rings[1:]]) for rings in data['coverage']]);polygons.append(actual)
 deviation=target.hausdorff_distance(actual)
 assert deviation<=.001,(sector['id'],deviation)
 rows.append({'id':sector['id'],'area_m2':actual.area,'max_boundary_deviation_m':deviation,'partial_cell':target.area<3999999.99})
 if not CHECK_ONLY:
  raw=json.dumps(data,separators=(',',':'));path.write_text(raw);sector['bytes']=len(raw.encode())
if not CHECK_ONLY:(O/'manifest.json').write_text(json.dumps(manifest,separators=(',',':')))
actual=unary_union(polygons)
report={'crs':'EPSG:32644','sectors':len(rows),'partial_cells':sum(r['partial_cell'] for r in rows),'source_coverage_area_km2':core.area/1e6,'generated_ground_area_km2':actual.area/1e6,'outside_area_beyond_1mm_m2':actual.difference(core.buffer(.001)).area,'missing_area_beyond_1mm_m2':core.difference(actual.buffer(.001)).area,'max_cell_boundary_deviation_m':max(r['max_boundary_deviation_m'] for r in rows),'note':'Visual coverage surface, not a land mask: water is drawn above it from mapped water/coast geometry. The neutral flat-reference background remains a full square.','rows':rows}
assert report['outside_area_beyond_1mm_m2']<.01 and report['missing_area_beyond_1mm_m2']<.01
(CONFIG['validation']/('runtime-coverage-surface.json' if CHECK_ONLY else 'coverage-surface.json')).write_text(json.dumps(report,indent=2));print(json.dumps({k:v for k,v in report.items() if k!='rows'},indent=2))
