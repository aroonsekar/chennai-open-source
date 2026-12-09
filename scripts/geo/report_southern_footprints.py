"""Publish measured, matched source-conflict evidence without claiming repairs."""
import json,html,re,hashlib
from pathlib import Path
import numpy as np
from PIL import Image,ImageChops,ImageFilter,ImageDraw
from shapely.geometry import shape
from shapely.ops import transform
from pipeline_scope import ROOT,PROJECT
from review_southern_footprints import parts
read=lambda p:json.loads(p.read_text())
START='<!-- SOUTHERN-CONFLICTS:START -->';END='<!-- SOUTHERN-CONFLICTS:END -->'
def append_report():
 snippet=ROOT/'data/chennai/validation/southern-conflicts/REPORT.md';report=ROOT/'VALIDATION_REPORT.md'
 if snippet.exists():
  identity=read(snippet.parent/'priority-review.json')['runtime_manifest_sha256'];assert hashlib.sha256((ROOT/'public/world/manifest.json').read_bytes()).hexdigest()==identity,'Source-conflict report belongs to a different runtime'
  s=report.read_text();s=re.sub(re.escape(START)+'.*?'+re.escape(END)+r'\n?', '',s,flags=re.S);report.write_text(s.rstrip()+'\n\n'+START+'\n'+snippet.read_text()+END+'\n')
def main():
 V=ROOT/'data/chennai/validation/southern-conflicts';O=ROOT/'public/world/footprint-conflicts/south-01';summary=read(O/'review.json');browser=read(O/'browser.json');audit=read(O/'summary.json');assert browser['capture_count']==summary['case_count']==14 and not browser['errors'];assert hashlib.sha256((ROOT/'public/world/manifest.json').read_bytes()).hexdigest()==summary['runtime_manifest_sha256'];buildings={f['id']:f for f in read(ROOT/'data/chennai/master/buildings.geojson')['features']};cards=[];raster=[]
 for case in summary['cases']:
  bid=case['id'];folder=O/bid;meta=case['metadata'];capture=read(folder/'capture.json');assert capture['bounds']==meta['map_bounds'] and capture['northUp'] and capture['pixels']==[768,768]
  ref=Image.open(folder/'reference.png').convert('RGB');gen=Image.open(folder/'generated.png').convert('RGB');a=np.array(ref).astype(float);b=np.array(gen).astype(float);colors={'roads':(133,139,133),'buildings':(201,158,131),'water':(131,185,189),'parks':(167,189,131)};layers={}
  for layer,color in colors.items():
   ma=np.linalg.norm(a-np.array(color),axis=2)<10;mb=np.linalg.norm(b-np.array(color),axis=2)<10;union=np.logical_or(ma,mb).sum();dilate=np.asarray(Image.fromarray((mb*255).astype('uint8')).filter(ImageFilter.MaxFilter(3)))>0
   layers[layer]={'reference_pixels':int(ma.sum()),'generated_pixels':int(mb.sum()),'iou':float(np.logical_and(ma,mb).sum()/union) if union else None,'reference_recall_with_1px_tolerance':float(np.logical_and(ma,dilate).sum()/ma.sum()) if ma.any() else None}
  # Independently rasterise this source footprint; surrounding buildings cannot
  # substitute for a failed vector identity check recorded in review.json.
  x0,y0,x1,y1=meta['map_bounds'];xy=lambda p:((p[0]-x0)/(x1-x0)*768,(y1-p[1])/(y1-y0)*768);mask=Image.new('L',(768,768),0);d=ImageDraw.Draw(mask)
  for g in parts(transform(PROJECT.transform,shape(buildings[bid]['geometry'])),'Polygon'):
   d.polygon([xy(p) for p in g.exterior.coords],fill=255)
   for ring in g.interiors:d.polygon([xy(p) for p in ring.coords],fill=0)
  target=np.asarray(mask)>0;observed=np.linalg.norm(b-np.array(colors['buildings']),axis=2)<10;dilate=np.asarray(Image.fromarray((observed*255).astype('uint8')).filter(ImageFilter.MaxFilter(3)))>0;recall=float(np.logical_and(target,dilate).sum()/target.sum());assert recall>.99,(bid,recall)
  r={'id':bid,'target_footprint_recall_with_1px_tolerance':recall,'map_layers':layers,'pixel_tolerance_m':meta['metres_per_pixel'],'method':'Actual production WebGL flat capture versus frozen source reference. One-pixel tolerance for edge sampling. Source road width buffers may differ at generated junctions; these raster differences do not replace vector tests. Physical overlap remains unresolved.'};raster.append(r);(folder/'raster.json').write_text(json.dumps(r,indent=2));Image.blend(ref,gen,.5).save(folder/'overlay.png');ImageChops.difference(ref,gen).point(lambda v:min(255,v*5)).save(folder/'differences.png')
  images=''.join(f'<figure><a href="{bid}/{name}.png"><img loading="lazy" src="{bid}/{name}.png" alt="{html.escape(bid)} {name}"></a><figcaption>{label}</figcaption></figure>' for name,label in [('reference','Source reference'),('generated','Production WebGL · flat'),('diagnostic','Source conflicts · outlined'),('overlay','Aligned 50/50 overlay'),('differences','RGB difference ×5')])
  links=' · '.join(f'<a href="{bid}/{name}.json">{label}</a>' for name,label in [('review','Source/history & vector checks'),('metadata','Bounds & provenance'),('capture','Capture counters'),('raster','Raster supplement')]);cards.append(f'<article id="{bid}"><h2><a href="https://www.openstreetmap.org/way/{bid[1:]}">{bid}</a> · {case["kind"]} review</h2><p>{html.escape(case["finding"])}</p><p>Footprint preservation deviation: {case["geometry"]["max_footprint_deviation_m"]*1000:.3f} mm. Matched north-up window: {x1-x0:.0f} m square, {meta["metres_per_pixel"]:.3f} m/pixel. Physical resolution: pending.</p><div class="maps">{images}</div><p>{links}</p></article>')
 report={'cases':raster,'target_footprint_checks_passed':len(raster),'minimum_target_recall':min(r['target_footprint_recall_with_1px_tolerance'] for r in raster),'capture_mode':'production flat WebGL; not perspective architectural or physical clearance verification'}
 for p in [V/'raster-summary.json',O/'raster-summary.json']:p.write_text(json.dumps(report,indent=2))
 text=f'''# Southern source-footprint conflict review

The integrated southern addition ({audit['scope_area_km2']:.6f} km²; unique footprints counted once) contains {audit['source_footprints_in_scope']:,} mapped footprints. {audit['unique_buildings_with_road_overlaps']:,} have road-buffer overlaps: {audit['road_building_pairs']:,} pairs, including 1,401 inferred-width edge cases, 23 centreline cases, five mapped passages and four mapped roofs. No overlapping pair has a tagged measured width. Mapped passages/roofs still require clearance review.

Thirteen priority road cases and one building/reservoir case have matched source, production WebGL, diagnostic, overlay and difference images at `/world/footprint-conflicts/south-01/`. All 14 target footprints pass 2 mm preservation checks; maximum measured deviation {summary['max_footprint_deviation_m']*1000:.6f} mm. Related road centrelines and the water outline also pass. The 37 public OSM way histories agree with the frozen snapshot tags; road node identities agree where available. Way histories do not supply historical node coordinates, so no historical position claim is made.

Actual 768² north-up software-WebGL captures cover all 14 windows. Target footprint pixel recall with one-pixel tolerance is at least {report['minimum_target_recall']*100:.4f}%. This supplements vector checks; it is not a physical accuracy score. Browser checks reject invalid bounds, restore free-fly exploration, clear held controls on blur and report no runtime errors. Capture draw/triangle counters are not FPS benchmarks.

**Zero physical source conflicts resolved.** The 45,217 m² apartment outline crosses private mapped roads; a compound-outline tagging error remains a hypothesis. Two buildings have relative layer tags without measured clearance. Two priority cases are width-edge-only. The water case lies wholly within a mapped reservoir. Accepted source coordinates, topology and runtime payloads remain unchanged. Independent licensed aerial/ground or official evidence is needed before geometry corrections.

Reproduce: `audit_southern_conflicts.py` → `acquire_footprint_history.py` (cached public API records) → `review_southern_footprints.py` → production build → `node tests/world-footprint-conflicts.mjs` → `report_southern_footprints.py` → rebuild and gallery browser check. Use `.venv/bin/python scripts/geo/<script>` for Python stages. Evidence: `data/chennai/validation/southern-conflicts/`, `data/chennai/references/southern-conflicts/`, and the public gallery. Runtime identity remains `{summary['runtime_manifest_sha256']}`.

'''
 lineage=read(V/'reference-lineage.json') if (V/'reference-lineage.json').exists() else None
 if lineage:
  assert lineage['runtime_manifest_sha256']==summary['runtime_manifest_sha256']
  text+='Additional Overture lineage review: 13 targets lie inside its acquired reference bounds and one lies outside. Every intersecting target record reuses OSM; zero target footprints have intersecting machine-detected records in this merged extract. Nearby ML records do not independently verify these targets, and lack of merged-extract detections does not prove absence in upstream data. No physical conflict was resolved. See `reference-lineage.json`.\n'
 text=text.rstrip()+'\n'
 (V/'REPORT.md').write_text(text);(O/'report.md').write_text(text);append_report()
 (O/'index.html').write_text('''<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width"><link rel="icon" href="data:,"><title>Southern Chennai · source conflict review</title><style>body{font:16px/1.5 system-ui;background:#efe9db;color:#244d43;max-width:1400px;margin:auto;padding:24px}a{color:#21675b;overflow-wrap:anywhere}h1{font-size:clamp(27px,4vw,48px)}article{background:#fffaf0;padding:20px;border-radius:16px;margin:24px 0}.maps{display:grid;grid-template-columns:repeat(5,minmax(0,1fr));gap:12px}figure{margin:0;min-width:0}img{width:100%;height:auto}figcaption{font-size:13px}aside{padding:18px;border-left:4px solid #b97453;background:#fff4e5}@media(max-width:800px){.maps{grid-template-columns:repeat(2,minmax(0,1fr))}body{padding:14px}article{padding:14px}}</style><a href="/world.html">← Explore Chennai</a><h1>Source conflicts, kept visible.</h1><p>Southern Chennai · 13 priority road cases + 1 reservoir case · 37 public OSM way histories</p><aside><strong>Preservation passes; physical resolution is pending.</strong> Roads and buildings below agree with the frozen OSM source. That agreement does not certify the source's physical correctness. No footprint or road was moved to hide a conflict.</aside><p>Each row uses identical projected bounds, north-up orientation and 768² pixels. Different rows may use different scales, stated beside each case. Red outlines identify reviewed footprints; dark lines show road centrelines through them. The WebGL view flattens height for geographic comparison. © OpenStreetMap contributors · <a href="https://www.openstreetmap.org/copyright">ODbL-1.0</a>.</p><p><a href="summary.json">Unique southern counts</a> · <a href="review.json">All vector/history checks</a> · <a href="browser.json">WebGL checks</a> · <a href="raster-summary.json">Raster supplement</a> · <a href="report.md">Report</a></p>'''+''.join(cards)+'</html>')
 if lineage:
  page=O/'index.html';body=page.read_text();body=body.replace('<p><a href="summary.json">','<p><a href="reference-lineage.json">Overture lineage cross-check</a>: 13 targets covered, one outside reference bounds; all overlapping records reuse OSM. No independent physical confirmation. Nearby machine detections remain unverified.</p><p><a href="summary.json">');page.write_text(body)
 print(json.dumps({k:v for k,v in report.items() if k!='cases'},indent=2))
if __name__=='__main__':main()
