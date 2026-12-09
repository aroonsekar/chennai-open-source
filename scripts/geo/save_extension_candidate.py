"""Save inspectable candidate artifacts and gallery without promoting runtime data."""
import hashlib
import json
import shutil
from pathlib import Path
from pipeline_scope import ROOT
E=ROOT/'data/chennai/experiments/south-01'
A=ROOT/'data/chennai/expansion/south-01'
O=A/'candidate'
G=ROOT/'public/world/expansion/south-01/candidate'
G.mkdir(parents=True,exist_ok=True)
source=json.loads((A/'source/acquisition.json').read_text())
audit=json.loads((A/'audit/metrics.json').read_text())
assert hashlib.sha256((ROOT/'public/world/manifest.json').read_bytes()).hexdigest()==audit['core_manifest_sha256']
manifest=json.loads((E/'world/manifest.json').read_text())
# Original coarse comparison is retained verbatim, including its one raster flag.
for name in ['summary.json','road-geometry.json','seams.json','comparison-summary.json']:
    shutil.copy(E/'validation'/name,O/name)
for sector in manifest['sectors']:
    sid=sector['id']
    folder=E/'validation'/sid
    reference=json.loads((folder/'reference.json').read_text())
    reference.update({'acquired':source['acquired_utc'],'snapshot':source['snapshot'],
                      'source_sha256':source['source_sha256'], 'raster_size':[768,768],
                      'source_scope':'Merged original core and south-01 source; full features deduplicated by OSM ID'})
    (folder/'reference.json').write_text(json.dumps(reference,indent=2))
    shutil.copy(folder/'reference.json',E/'world/comparisons'/sid/'reference.json')
    report=folder/'report.md'
    report.write_text(report.read_text().replace('Performance is in ../browser/report.json; no per-sector FPS claim inferred from that run.', 'Capture resource counters are in performance.json; these counters alone are not an FPS benchmark.'))
    shutil.copy(report,E/'world/comparisons'/sid/'report.md')
shutil.copytree(E/'world/comparisons',G/'comparisons',dirs_exist_ok=True)
shutil.copy(E/'world/coverage.html',G/'coverage.html')
# Snapshot the candidate source-to-runtime output, never into public/world/*.json.
W=O/'world';W.mkdir(exist_ok=True)
shutil.copy(E/'world/manifest.json',W/'manifest.json')
payloads=[]
for sector in manifest['sectors']:
    for suffix in ['.json','.json.gz']:
        file=E/'world'/f'{sector["id"]}{suffix}'
        shutil.copy(file,W/file.name)
        payloads.append({'file':file.name,'sha256':hashlib.sha256(file.read_bytes()).hexdigest(),'bytes':file.stat().st_size})
(O/'payloads.json').write_text(json.dumps({'status':'isolated nominal-height candidate, not promoted','files':payloads},indent=2))
D=G/'raster-detail';D.mkdir(exist_ok=True)
for name in ['reference.png','generated.png','capture.json']:
    shutil.copy(E/'validation-detail/utm44-209-709'/name,D/name)
ref=json.loads((E/'validation-detail/utm44-209-709/reference.json').read_text())
ref.update({'acquired':source['acquired_utc'],'snapshot':source['snapshot'],'source_sha256':source['source_sha256']})
(D/'reference.json').write_text(json.dumps(ref,indent=2))
for name in ['geometry.json','raster-diagnostic.json','browser.json','mesh-3d.json','road-geometry.json','seams.json','comparison-summary.json']:
    shutil.copy(O/name,G/name)
for name in ['oblique-low.png','oblique-medium.png']:shutil.copy(O/name,G/name)
page=G/'coverage.html'
intro='''<p><strong>45 isolated candidate cells; 117 accepted core cells remain the public world.</strong> Independent checks retain all 11,465 mapped footprints, existing core-edge coverage and 9 northern XY joins. Nominal bridge/tunnel layers have NOT passed continuous-profile, terrain or vertical-seam acceptance.</p><p>The original 768 px raster threshold passes 44/45 cells. The remaining cell has 8 antialiased road-edge pixels; its actual road mesh has no missing area beyond 2 mm, and its matched 3072 px comparison passes. The original flag is retained below. <a href="raster-diagnostic.json">Diagnosis</a> · <a href="raster-detail/reference.png">3072 px reference</a> · <a href="raster-detail/generated.png">3072 px render</a> · <a href="geometry.json">Independent geometry report</a> · <a href="browser.json">Software-browser measurements</a> · <a href="../">Source acquisition</a></p><p>Sparse mapped buildings are a source-coverage limitation, not empty land. No random infill.</p><p><img src="oblique-medium.png" style="max-width:100%;width:100%" alt="Isolated nominal-height southern candidate rendered by the production explorer"></p>'''
page.write_text(page.read_text().replace('<h1>Chennai · geographic comparison atlas</h1>','<h1>Southern candidate · geographic comparisons</h1>'+intro))
link='<p><a href="candidate/coverage.html">Isolated candidate comparisons (not promoted) ↗</a></p>'
source_page=G.parent/'index.html';text=source_page.read_text()
if link not in text:source_page.write_text(text.replace('<h1>Southern extension · source audit</h1>','<h1>Southern extension · source audit</h1>'+link))
print('Saved 45 candidate payloads and comparison galleries; accepted manifest unchanged.')
