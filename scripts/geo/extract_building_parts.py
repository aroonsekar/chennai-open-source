"""Retain mapped building parts separately from base footprints."""
import osmium,json
from shapely.geometry import shape,box,mapping
from pathlib import Path
if (Path(__file__).resolve().parents[2]/'data/chennai/master/runtime-catalogue.json').exists():
 raise RuntimeError('Core-only extractor: expanded sources are installed. Use an isolated acquisition pipeline; replay old core extraction at b4944c9.')
factory=osmium.geom.GeoJSONFactory();found=[];region=box(80.18,12.9,80.32,13.12)
for o in osmium.FileProcessor('data/chennai/raw/southern-zone.osm.pbf').with_locations().with_areas().with_filter(osmium.filter.KeyFilter('building:part')):
 if not o.is_area():continue
 inside=False
 for ring in o.outer_rings():
  for n in ring:
   if 80.18<=n.lon<=80.32 and 12.9<=n.lat<=13.12:inside=True;break
  if inside:break
 if not inside:continue
 t=dict(o.tags);g=shape(json.loads(factory.create_multipolygon(o)));id=('w' if o.from_way() else 'r')+str(o.orig_id());found.append({'type':'Feature','id':id,'properties':{**t,'osm_id':id,'source':'OpenStreetMap'},'geometry':mapping(g)})
Path('data/chennai/master/building-parts.geojson').write_text(json.dumps({'type':'FeatureCollection','features':found},separators=(',',':')))
print('PARTS',len(found))
