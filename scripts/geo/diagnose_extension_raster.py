"""Retain a small-feature raster flag; resolve geometry separately at matched scale."""
import json,os
from pathlib import Path
import numpy as np
from PIL import Image,ImageFilter
from shapely.geometry import Polygon,shape,box
from shapely.ops import transform,unary_union
from pipeline_scope import ROOT,PROJECT
from ribbon_profiles import width

E=Path(os.environ.get('WORLD_EXTENSION_ROOT',str(ROOT/'data/chennai/experiments/south-01')))
O=Path(os.environ.get('WORLD_EXTENSION_REPORT_ROOT',str(ROOT/'data/chennai/expansion/south-01/candidate')))
V=Path(os.environ.get('WORLD_EXTENSION_VALIDATION_ROOT',str(E/'validation')))
D=Path(os.environ.get('WORLD_EXTENSION_DETAIL_ROOT',str(E/'validation-detail')))
T=Path(os.environ.get('WORLD_EXTENSION_TRIANGLES',str(E/'diagnostic-road-triangles.json')))
ID='utm44-209-709'
colour=np.array([133,139,133])

def raster(folder):
    a=np.asarray(Image.open(folder/'reference.png').convert('RGB')).astype(float)
    b=np.asarray(Image.open(folder/'generated.png').convert('RGB')).astype(float)
    assert a.shape==b.shape
    ma=np.linalg.norm(a-colour,axis=2)<10;mb=np.linalg.norm(b-colour,axis=2)<10
    dilate=np.asarray(Image.fromarray((mb*255).astype('uint8')).filter(ImageFilter.MaxFilter(3)))>0
    ys,xs=np.where(ma&~dilate)
    return {'size':[a.shape[1],a.shape[0]],'metres_per_pixel':2000/a.shape[0],
            'reference_pixels':int(ma.sum()),'rendered_pixels':int(mb.sum()),
            'iou':float((ma&mb).sum()/(ma|mb).sum()),'recall_1px':float((ma&dilate).sum()/ma.sum()),
            'unmatched_pixels':int((ma&~dilate).sum()),
            'outliers':[{'pixel':[int(x),int(y)],'reference_rgb':a[y,x].astype(int).tolist(),
                         'generated_rgb':b[y,x].astype(int).tolist()} for x,y in zip(xs,ys)]}

coarse=raster(V/ID)
detail=raster(D/ID)
assert coarse['size']==[768,768] and detail['size']==[3072,3072]
scope=shape(json.loads((E/'scope-projected.json').read_text())).intersection(box(418000,1418000,420000,1420000))
roads=[]
for f in json.loads((E/'source/roads.geojson').read_text())['features']:
    g=transform(PROJECT.transform,shape(f['geometry']))
    buffer=g.buffer(width(f['properties'])/2,cap_style=1,join_style=1,quad_segs=3)
    if buffer.intersects(scope):roads.append(buffer.intersection(scope))
source=unary_union(roads)
triangles=json.loads(T.read_text())['triangles']
actual=unary_union([Polygon([(x,y) for x,y,z in t]) for t in triangles])
mesh={'triangles':len(triangles),'source_area_m2':source.area,'actual_area_m2':actual.area,
      'boundary_deviation_m':source.hausdorff_distance(actual),
      'missing_beyond_2mm_m2':source.difference(actual.buffer(.002)).area,
      'excess_beyond_2mm_m2':actual.difference(source.buffer(.002)).area}
assert detail['recall_1px']>.97 and mesh['boundary_deviation_m']<.002
assert mesh['missing_beyond_2mm_m2']<.001 and mesh['excess_beyond_2mm_m2']<.001
# The observed edge color is exactly 75% road + 25% neutral ground in byte RGB.
blend=np.floor(.75*colour+.25*np.array([232,225,203])+.5).astype(int).tolist()
report={'id':ID,'crs':'EPSG:32644','bounds':[418000,1418000,420000,1420000],
        'orientation':'north-up','coarse':coarse,'detail':detail,'actual_mesh':mesh,
        'predicted_75_percent_road_coverage_rgb':blend,
        'all_coarse_outlier_pixels_equal_blend':all(p['generated_rgb']==blend for p in coarse['outliers']),
        'finding':f"There are {coarse['unmatched_pixels']} unmatched source-color pixels at 768px. The matched 3072px recall passes and actual road triangles have no missing area beyond 2mm. Pixel RGB values and blend agreement remain recorded for diagnosis. The original 768px flag and threshold are unchanged.",
        'scope':'Road-buffer XY fidelity only; inferred widths, source completeness and vertical design remain separate.'}
(O/'raster-diagnostic.json').write_text(json.dumps(report,indent=2))
print(json.dumps(report,indent=2))
