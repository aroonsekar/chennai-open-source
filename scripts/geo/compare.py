"""Matched-bounds raster supplement to primary geometry metrics."""
import json,html,shutil
from pathlib import Path
import numpy as np
from PIL import Image,ImageFilter,ImageChops,ImageDraw
from pipeline_scope import settings
ROOT=Path(__file__).resolve().parents[2];CONFIG=settings();V=CONFIG['validation'];OUT=CONFIG['output'];reports=[]
colors={'roads':(133,139,133),'buildings':(201,158,131),'water':(131,185,189),'parks':(167,189,131)}
for folder in sorted(V.glob('utm44-*')):
 if not (folder/'generated.png').exists():continue
 ref=Image.open(folder/'reference.png').convert('RGB');gen=Image.open(folder/'generated.png').convert('RGB');a=np.asarray(ref).astype(float);b=np.asarray(gen).astype(float);metrics=json.loads((folder/'metrics.json').read_text());raster={}
 for layer,c in colors.items():
  ma=np.linalg.norm(a-np.array(c),axis=2)<10;mb=np.linalg.norm(b-np.array(c),axis=2)<10;union=np.logical_or(ma,mb).sum();intersection=np.logical_and(ma,mb).sum();dilate=np.asarray(Image.fromarray((mb*255).astype('uint8')).filter(ImageFilter.MaxFilter(3)))>0
  raster[layer]={'iou':float(intersection/union) if union else None,'source_pixels':int(ma.sum()),'generated_pixels':int(mb.sum()),'source_recall_with_1px_tolerance':float(np.logical_and(ma,dilate).sum()/ma.sum()) if ma.sum() else None}
 metrics['raster']=raster;metrics['raster_note']='768² matched north-up, 2.604 m/pixel; 1px tolerance for raster edges. Source fidelity, not survey accuracy.'
 geo_pass=metrics['missing_road_length_m']<.01 and metrics['max_footprint_hausdorff_m']<=.01 and metrics['represented_buildings']==metrics['source_buildings'];raster_pass=all(v['source_recall_with_1px_tolerance'] is None or v['source_recall_with_1px_tolerance']>.97 for v in raster.values());metrics['status']='source-fidelity validated; architectural review pending' if geo_pass and raster_pass else 'needs investigation';(folder/'metrics.json').write_text(json.dumps(metrics,indent=2));reports.append(metrics)
 Image.blend(ref,gen,.5).save(folder/'overlay.png');diff=ImageChops.difference(ref,gen);diff=diff.point(lambda v:min(255,v*5));diff.save(folder/'differences.png')
 (folder/'report.md').write_text(f"# {folder.name}\n\nStatus: {metrics['status']}.\n\nRoad length: {metrics['road_length_m']:.1f} m; missing: {metrics['missing_road_length_m']:.6f} m. Footprints represented: {metrics['represented_buildings']}/{metrics['source_buildings']}. Maximum polygon deviation: {metrics['max_footprint_hausdorff_m']:.6f} m.\n\nSource/model overlaps: {metrics['building_road_overlap_count']} buildings with road buffers; {metrics['building_water_overlap_count']} with water. Inferred heights: {metrics['height_inferred']}.\n\nLandmark orientation and architectural recognition: not yet independently verified. No claim of complete real-world feature coverage.\n\nSee metrics.json for category raster IoU and tolerant recall. Capture resource counters are in performance.json; these counters alone are not an FPS benchmark.\n")
# Gallery is compact and links matching bounds for every captured sector.
gallery=OUT/'comparisons';gallery.mkdir(exist_ok=True)
for r in reports:
 dest=gallery/r['id'];dest.mkdir(exist_ok=True)
 for name in ['reference.png','generated.png','overlay.png','differences.png','metrics.json','report.md','reference.json','performance.json']:shutil.copy(V/r['id']/name,dest/name)
rows=''.join(f'<article><h2>{r["id"]}</h2><p>{r["status"]}</p><div>'+''.join(f'<figure><a href="comparisons/{r["id"]}/{n}.png"><img loading="lazy" src="comparisons/{r["id"]}/{n}.png"></a><figcaption>{n}</figcaption></figure>' for n in ['reference','generated','overlay','differences'])+f'</div><a href="comparisons/{r["id"]}/metrics.json">Measured metrics</a> · <a href="comparisons/{r["id"]}/performance.json">Capture resource counters</a></article>' for r in reports)
(OUT/'coverage.html').write_text('<!doctype html><meta charset="utf-8"><link rel="icon" href="data:,"><meta name="viewport" content="width=device-width"><title>Chennai geographic validation</title><style>body{font:14px Arial;background:#f2eddf;color:#31594d;margin:32px}article{margin:25px 0;background:#fff8e8;padding:20px;border-radius:16px}article div{display:flex;flex-wrap:wrap}figure{margin:5px;max-width:23%}img{width:100%}a{color:#33755e}@media(max-width:700px){figure{max-width:46%}}</style><h1>Chennai · geographic comparison atlas</h1><p>Detailed generation is limited to the Chennai core. Full southern OMR/ECR corridor is acquired in the regional source but not reconstructed. Status measures fidelity to OSM source, not real-world survey accuracy or completed architectural review.</p><p>© OpenStreetMap contributors · <a href="https://www.openstreetmap.org/copyright">ODbL</a>. All comparisons: identical EPSG:32644 bounds, north-up, 2 km square, 768 pixels.</p><p><a href="master-coverage.png">Full master coverage</a> · <a href="core-coverage.png">Core source-fidelity coverage</a> · <a href="museum-study/">Museum Theatre architectural comparison</a></p>'+rows)
if CONFIG['candidate']:
 page=OUT/'coverage.html'
 page.write_text(page.read_text().replace('Detailed generation is limited to the Chennai core. Full southern OMR/ECR corridor is acquired in the regional source but not reconstructed.', 'ISOLATED SOUTHERN CANDIDATE. Geographic comparisons only; nominal vertical layers have not passed road-profile/terrain validation. Not promoted to the public world.').replace('<p><a href="master-coverage.png">Full master coverage</a> · <a href="core-coverage.png">Core source-fidelity coverage</a> · <a href="museum-study/">Museum Theatre architectural comparison</a></p>', ''))
if not CONFIG['candidate'] and (OUT/'generated-scope.geojson').exists():
 manifest=json.loads((OUT/'manifest.json').read_text());coverage=manifest['coverage_summary'];paths=[]
 for expansion in manifest['expansions']:
  if expansion.get('raster_diagnosis'):paths.append(expansion['raster_diagnosis'])
  paths.extend(expansion.get('raster_diagnoses',[]))
 notes=[]
 for diagnostic in dict.fromkeys(paths):
  record=json.loads((OUT/diagnostic.removeprefix('/world/')).read_text())
  notes.append(f"<p>Coarse raster flag {record['id']}: {record['coarse']['unmatched_pixels']} boundary-colour pixels. Actual-triangle geometry and separately matched detailed views diagnose sampling. Original thresholds/flags remain visible. <a href='{diagnostic}'>Measured diagnosis</a>.</p>")
 note=''.join(notes)
 page=OUT/'coverage.html'
 page.write_text(page.read_text().replace('Detailed generation is limited to the Chennai core.', f"The runtime includes {coverage['sectors']} streamed cells across {coverage['area_km2']:.3f} km², including offshore area.").replace('Core source-fidelity coverage','Generated source-fidelity coverage').replace('<h1>Chennai · geographic comparison atlas</h1>','<h1>Chennai · geographic comparison atlas</h1>'+note))
summary={'compared':len(reports),'source_fidelity_passed':sum(r['status'].startswith('source-fidelity') for r in reports),'needs_investigation':[r['id'] for r in reports if r['status']=='needs investigation']};(V/'comparison-summary.json').write_text(json.dumps(summary,indent=2));print(json.dumps(summary,indent=2))
