"""Independent source rasteriser with supersampling and correct polygon-hole compositing."""
import json,sys,math,os
from pathlib import Path
from shapely.geometry import shape,box
from shapely.ops import transform,unary_union,polygonize
from shapely import union_all
from shapely.strtree import STRtree
from pyproj import Transformer
from PIL import Image,ImageDraw
from parameters import number,length
from pipeline_scope import settings
from coastline import sea_from_coastline
root=Path('data/chennai');config=settings();manifest=json.load(open(config['output']/'manifest.json'));project=Transformer.from_crs(4326,32644,always_xy=True).transform;core=config['scope'];layers={};widths={'motorway':16,'trunk':14,'primary':12,'secondary':10,'tertiary':8,'residential':6,'unclassified':6,'service':4,'living_street':5}
for layer in ['water','parks','roads','buildings']:
 gs=[]
 features=json.load(open(config['source']/f'{layer}.geojson'))['features']
 if layer=='buildings':features+=json.load(open(config['source']/'building-parts.geojson'))['features']
 for f in features:
  g=transform(project,shape(f['geometry']));p=f['properties']
  if layer=='roads':
   w=max(2,min(40,length(p['width'],6))) if p.get('width') else max(3,min(40,number(p['lanes'],2)*3.2)) if p.get('lanes') else widths.get(p.get('highway','').replace('_link',''),6);g=g.buffer(w/2,cap_style=1,join_style=1,quad_segs=3)
  gs.append(g)
 layers[layer]=gs
sea=sea_from_coastline([transform(project,shape(f['geometry'])) for f in json.load(open(config['source']/'coastline.geojson'))['features']],core);layers['water']+=sea;trees={k:STRtree(v) for k,v in layers.items()};colours={'water':'#83b9bd','parks':'#a7bd83','roads':'#858b85','buildings':'#c99e83'};res=3072;output_res=int(os.environ.get('GEO_REFERENCE_PIXELS','768'))
if output_res!=768 and not config['candidate']:raise ValueError('Alternate reference resolution is restricted to isolated candidates')
assert output_res in [768,3072]
for s in manifest['sectors']:
 if len(sys.argv)>1 and s['id'] not in sys.argv[1:]:continue
 ox,oy=s['origin'];tile=box(*s['bounds']).intersection(core);im=Image.new('RGB',(res,res),'#e8e1cb')
 for layer,gs in layers.items():
  for i in trees[layer].query(tile,predicate='intersects'):
   g=gs[int(i)].intersection(tile);polys=[g] if g.geom_type=='Polygon' else list(getattr(g,'geoms',[]))
   for poly in polys:
    if poly.geom_type!='Polygon':continue
    coords=[((x-ox)/2000*res,(oy-y)/2000*res) for x,y in poly.exterior.coords]
    if not poly.interiors:ImageDraw.Draw(im).polygon(coords,fill=colours[layer])
    else:
     mask=Image.new('L',(res,res),0);draw=ImageDraw.Draw(mask);draw.polygon(coords,fill=255)
     for ring in poly.interiors:draw.polygon([((x-ox)/2000*res,(oy-y)/2000*res) for x,y in ring.coords],fill=0)
     im.paste(colours[layer],mask=mask)
 im=im.resize((output_res,output_res),Image.Resampling.BOX);im.save(config['validation']/s['id']/'reference.png');meta=config['validation']/s['id']/'reference.json';d=json.loads(meta.read_text());d['rasterisation']=f'{res/output_res:g}x source rasterisation; holes preserve underlying layers';d['raster_size']=[output_res,output_res];d['metres_per_pixel']=2000/output_res;meta.write_text(json.dumps(d,indent=2));print(s['id'],flush=True)
