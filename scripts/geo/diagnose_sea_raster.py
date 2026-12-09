"""Retain a small-feature raster flag; resolve geometry separately at matched scale."""
import json,os,hashlib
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
ID='utm44-212-702'
colour=np.array([131,185,189])

def raster(folder,span=2000):
    a=np.asarray(Image.open(folder/'reference.png').convert('RGB')).astype(float)
    b=np.asarray(Image.open(folder/'generated.png').convert('RGB')).astype(float)
    assert a.shape==b.shape
    ma=np.linalg.norm(a-colour,axis=2)<10;mb=np.linalg.norm(b-colour,axis=2)<10
    dilate=np.asarray(Image.fromarray((mb*255).astype('uint8')).filter(ImageFilter.MaxFilter(3)))>0
    ys,xs=np.where(ma&~dilate)
    return {'size':[a.shape[1],a.shape[0]],'metres_per_pixel':span/a.shape[0],
            'reference_pixels':int(ma.sum()),'rendered_pixels':int(mb.sum()),
            'iou':float((ma&mb).sum()/(ma|mb).sum()),'recall_1px':float((ma&dilate).sum()/ma.sum()),
            'unmatched_pixels':int((ma&~dilate).sum()),
            'outliers':[{'pixel':[int(x),int(y)],'reference_rgb':a[y,x].astype(int).tolist(),
                         'generated_rgb':b[y,x].astype(int).tolist()} for x,y in zip(xs,ys)]}

coarse=raster(V/ID)
detail=raster(D/ID)
assert coarse['size']==[768,768] and detail['size']==[3072,3072]
from coastline import sea_from_coastline
scope=shape(json.loads((E/'scope-projected.json').read_text()))
coast=[transform(PROJECT.transform,shape(f['geometry'])) for f in json.loads((E/'source/coastline.geojson').read_text())['features']]
source=unary_union(sea_from_coastline(coast,scope)).intersection(box(424000,1404000,426000,1406000))
triangles=json.loads(T.read_text())['triangles']
actual=unary_union([Polygon([(x,y) for x,y,z in t]) for t in triangles])
mesh={'triangles':len(triangles),'source_area_m2':source.area,'actual_area_m2':actual.area,
      'boundary_deviation_m':source.hausdorff_distance(actual),
      'missing_beyond_2mm_m2':source.difference(actual.buffer(.002)).area,
      'excess_beyond_2mm_m2':actual.difference(source.buffer(.002)).area}
crop=raster(D/'sea-crop',100)
reference=json.loads((D/'sea-crop/reference.json').read_text());capture=json.loads((D/'sea-crop/capture.json').read_text());assert reference['bounds']==capture['bounds']
from shapely.geometry import Point
edge_distances=[]
for result in [coarse,detail]:
 pitch=result['metres_per_pixel']
 for pixel in result['outliers']:
  x,y=pixel['pixel'];point=Point(424000+(x+.5)*pitch,1406000-(y+.5)*pitch)
  edge_distances.append(source.boundary.distance(point)/pitch)
edge_max=max(edge_distances,default=0)

# Compare the observed partial-coverage RGB with 75% water + 25% ground, allowing one byte of GPU resolve rounding.
blend=np.floor(.75*colour+.25*np.array([232,225,203])+.5).astype(int).tolist()
report={'id':ID,'crs':'EPSG:32644','bounds':[424000,1404000,426000,1406000],
        'orientation':'north-up','category':'water','coarse':coarse,'detail':detail,'crop':{**crop,'bounds':reference['bounds']},'actual_mesh':mesh,'maximum_unmatched_pixel_center_distance_from_boundary_pixels':edge_max,
        'predicted_75_percent_water_coverage_rgb':blend,
        'all_coarse_outliers_match_blend_with_1byte_rounding':all(max(abs(a-b) for a,b in zip(p['generated_rgb'],blend))<=1 for p in coarse['outliers']),
        'finding':f"The full-sector 768px and 3072px colour thresholds remain flagged ({coarse['recall_1px']:.6f} / {detail['recall_1px']:.6f} recall). Every unmatched pixel is at the true water boundary within one pixel; coarse RGB matches partial water coverage within one byte. A separately matched 100 m / 1024px crop passes, and actual sea triangles preserve the source footprint within 2mm. No raster threshold is relaxed. This diagnostic certifies source geometry, not architectural/survey acceptance.",
        'scope':'Coastline-derived sea XY fidelity. Source-side probes independently classify water versus land; no survey accuracy claim.'}
report['status']='geometry verified; raster sampling flag retained' if crop['recall_1px']>.97 and mesh['boundary_deviation_m']<.002 and mesh['missing_beyond_2mm_m2']<.001 and mesh['excess_beyond_2mm_m2']<.001 and edge_max<1 and report['all_coarse_outliers_match_blend_with_1byte_rounding'] else 'needs investigation'
proof=[E/'ribbon-elevations/terrain-pilot'/f'{ID}.json',E/'source/coastline.geojson',E/'scope-projected.json',T,V/ID/'generated.png',V/ID/'reference.png',D/ID/'generated.png',D/ID/'reference.png',D/'sea-crop/generated.png',D/'sea-crop/reference.png']
report['proof_hashes']={str(p.resolve().relative_to(ROOT)):hashlib.sha256(p.read_bytes()).hexdigest() for p in proof}
(O/'sea-raster-diagnostic.json').write_text(json.dumps(report,indent=2))
print(json.dumps(report,indent=2))

assert report['status']=='geometry verified; raster sampling flag retained'
