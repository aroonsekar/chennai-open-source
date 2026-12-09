"""Create a reproducible matched source crop for a thin sea-coverage sector."""
import sys,json
from pathlib import Path
from shapely.geometry import shape,box
from shapely.ops import transform,unary_union
from PIL import Image,ImageDraw
from coastline import sea_from_coastline,polygons
from pipeline_scope import PROJECT,ROOT
identifier=sys.argv[1];sid=sys.argv[2];assert __import__('re').fullmatch(r'south-\d{2}',identifier)
E=ROOT/'data/chennai/experiments'/identifier;O=E/'validation-detail/sea-crop';O.mkdir(exist_ok=True);scope=shape(json.load(open(E/'scope-projected.json')));coast=[transform(PROJECT.transform,shape(f['geometry'])) for f in json.load(open(E/'source/coastline.geojson'))['features']];sea=unary_union(sea_from_coastline(coast,scope));x,y=map(int,sid.split('-')[1:]);tile=box(x*2000,y*2000,(x+1)*2000,(y+1)*2000);p=sea.intersection(tile).representative_point();bounds=[p.x-50,p.y-50,p.x+50,p.y+50];g=sea.intersection(box(*bounds));im=Image.new('RGB',(4096,4096),'#e8e1cb');d=ImageDraw.Draw(im)
for q in polygons(g):
 d.polygon([((x-bounds[0])/100*4096,(bounds[3]-y)/100*4096) for x,y in q.exterior.coords],fill='#83b9bd')
 for ring in q.interiors:d.polygon([((x-bounds[0])/100*4096,(bounds[3]-y)/100*4096) for x,y in ring.coords],fill='#e8e1cb')
im.resize((1024,1024),Image.Resampling.BOX).save(O/'reference.png');r={'bounds':bounds,'crs':'EPSG:32644','orientation':'north-up','raster_size':[1024,1024],'metres_per_pixel':100/1024,'source':'Pinned OSM directed coastline and exact acquisition scope','purpose':'Matched 100m crop at the very narrow partial coverage edge, supplementing full-sector 768/3072 maps.','attribution':'© OpenStreetMap contributors, ODbL-1.0'};(O/'reference.json').write_text(json.dumps(r,indent=2));print(bounds)
