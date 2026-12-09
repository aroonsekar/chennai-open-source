"""Measured core and master coverage maps. Never colour pending areas as complete."""
import json
from pathlib import Path
from shapely.geometry import shape,box
from pipeline_scope import settings
from sector_edges import cell_coverage
scope=settings()['scope']
from shapely.ops import transform
from pyproj import Transformer
from PIL import Image,ImageDraw
root=Path('data/chennai');out=Path('public/world');p=Transformer.from_crs(4326,32644,always_xy=True).transform
manifest=json.loads((out/'manifest.json').read_text());r=json.loads((root/'master/extent.json').read_text());coast=json.loads((root/'master/master-coastline.geojson').read_text())['features'];bounds=[77.3,7.9,80.5,13.2]
im=Image.new('RGB',(700,1100),'#e8e1cb');d=ImageDraw.Draw(im)
def xy(lon,lat):return ((lon-bounds[0])/(bounds[2]-bounds[0])*700,(bounds[3]-lat)/(bounds[3]-bounds[1])*1100)
for f in json.loads((root/'master/boundary.geojson').read_text())['features']:
 g=shape(f['geometry'])
 for poly in ([g] if g.geom_type=='Polygon' else g.geoms):d.polygon([xy(a,b) for a,b in poly.exterior.coords],fill='#dbbb91')
for f in coast:d.line([xy(*c) for c in f['geometry']['coordinates']],fill='#44898b',width=2)
for s in manifest['sectors']:
 g=cell_coverage(scope,s['bounds'])
 g=transform(Transformer.from_crs(32644,4326,always_xy=True).transform,g)
 for poly in ([g] if g.geom_type=='Polygon' else g.geoms):d.polygon([xy(*p) for p in poly.exterior.coords],fill='#608d75')
d.rectangle((15,15,680,110),fill='#fff6e0');d.text((30,30),'CHENNAI MASTER COVERAGE / EPSG:4326 display',fill='#254f47');d.text((30,52),'Green: generated source coverage (architecture pending)',fill='#254f47');d.text((30,72),'Ochre: master coastal study envelope — NOT reconstructed',fill='#754b2e');d.text((20,1075),'Source: OpenStreetMap contributors / ODbL',fill='#254f47');im.save(out/'master-coverage.png')
# Core grid view uses exact projected geometry, scale and sector IDs.
diagnosed={sid for expansion in manifest.get('expansions',[]) for sid in [*expansion.get('coarse_raster_flags',[]),expansion.get('coarse_raster_flag')] if sid}
im=Image.new('RGB',(1000,1200),'#e8e1cb');d=ImageDraw.Draw(im);x0=min(s['bounds'][0] for s in manifest['sectors']);y0=min(s['bounds'][1] for s in manifest['sectors']);x1=max(s['bounds'][2] for s in manifest['sectors']);y1=max(s['bounds'][3] for s in manifest['sectors']);scale=min(940/(x1-x0),1050/(y1-y0))
for s in manifest['sectors']:
 a,b,c,e=s['bounds'];rect=(30+(a-x0)*scale,80+(y1-e)*scale,30+(c-x0)*scale,80+(y1-b)*scale);metric=root/'validation'/s['id']/'metrics.json';state=json.loads(metric.read_text()).get('status','') if metric.exists() else '';color='#608d75' if state.startswith('source-fidelity') else '#7fabc1' if s['id'] in diagnosed else '#dfbd8c';g=cell_coverage(scope,s['bounds'])
 for poly in ([g] if g.geom_type=='Polygon' else g.geoms):d.polygon([(30+(x-x0)*scale,80+(y1-y)*scale) for x,y in poly.exterior.coords],fill=color,outline='#fff6e0')
 d.text((rect[0]+3,rect[1]+3),s['id'].replace('utm44-',''),fill='#254f47')
d.text((30,20),'GENERATED COVERAGE — Green: source fidelity; Blue: diagnosed raster flag',fill='#254f47');d.text((30,45),f"{len(manifest['sectors'])} cells; source coverage clipped exactly. Architecture and full corridor incomplete.",fill='#254f47');d.text((30,1150),'Source: OpenStreetMap contributors / ODbL. EPSG:32644, north up.',fill='#254f47');im.save(out/'core-coverage.png')
