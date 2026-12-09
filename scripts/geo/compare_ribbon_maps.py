"""Raster supplement for actual experimental triangles; accepted gallery untouched."""
import json,shutil
from pathlib import Path
import numpy as np
from PIL import Image,ImageFilter,ImageChops
R=Path(__file__).resolve().parents[2];V=R/'data/chennai/validation';E=R/'data/chennai/experiments/ribbon-elevations/constrained/comparisons';rows=[];colors={'roads':(133,139,133),'buildings':(201,158,131),'water':(131,185,189),'parks':(167,189,131)}
for p in sorted(E.glob('utm44-*')):
 ref=Image.open(V/p.name/'reference.png').convert('RGB');gen=Image.open(p/'generated.png').convert('RGB');a=np.asarray(ref).astype(float);b=np.asarray(gen).astype(float);raster={}
 if ref.size!=gen.size:raise RuntimeError('Bounds/scale mismatch: '+p.name)
 for name,c in colors.items():
  ma=np.linalg.norm(a-np.array(c),axis=2)<10;mb=np.linalg.norm(b-np.array(c),axis=2)<10;u=np.logical_or(ma,mb).sum();i=np.logical_and(ma,mb).sum();dilate=np.asarray(Image.fromarray((mb*255).astype('uint8')).filter(ImageFilter.MaxFilter(3)))>0
  raster[name]={'iou':float(i/u) if u else None,'source_pixels':int(ma.sum()),'source_recall_with_1px_tolerance':float(np.logical_and(ma,dilate).sum()/ma.sum()) if ma.sum() else None}
 row={'id':p.name,'raster':raster,'passed':all(r['source_recall_with_1px_tolerance'] is None or r['source_recall_with_1px_tolerance']>.97 for r in raster.values())};rows.append(row)
 shutil.copy(V/p.name/'reference.png',p/'reference.png');shutil.copy(V/p.name/'reference.json',p/'reference.json');Image.blend(ref,gen,.5).save(p/'overlay.png');ImageChops.difference(ref,gen).point(lambda v:min(255,v*5)).save(p/'differences.png');(p/'metrics.json').write_text(json.dumps(row,indent=2))
 if p.name in ['utm44-206-719','utm44-208-721','utm44-209-721','utm44-210-722']:
  sample=V/'ribbon-map-samples'/p.name;sample.mkdir(parents=True,exist_ok=True)
  for name in ['reference.png','reference.json','generated.png','overlay.png','differences.png','metrics.json']:shutil.copy(p/name,sample/name)
report={'sectors':len(rows),'passed':sum(r['passed'] for r in rows),'failed':[r['id'] for r in rows if not r['passed']],'method':'768² north-up orthographic, same EPSG:32644 2 km sector bounds and categorical palette. Actual reconstructed triangle XY, not stored source-road fallback polygons. Geometry/height checks remain primary; raster recall permits one pixel at edges.','rows':rows}
(V/'ribbon-map-comparisons.json').write_text(json.dumps(report,indent=2));print(json.dumps({k:v for k,v in report.items() if k!='rows'},indent=2))
if report['failed'] or report['sectors']!=117:raise RuntimeError('Experimental map comparison acceptance failed')
