"""Seal and save continuous-profile evidence; no runtime/source promotion."""
import hashlib,json,shutil,math
from pathlib import Path
from datetime import datetime,timezone
from pipeline_scope import ROOT
from derived_layers import source_fields
from ribbon_geometry import generation_signature
E=ROOT/'data/chennai/experiments/south-01'
V=E/'validation';D=E/'ribbon-elevations/terrain-pilot'
O=ROOT/'data/chennai/expansion/south-01/profiles'
G=ROOT/'public/world/expansion/south-01/profiles'
O.mkdir(parents=True,exist_ok=True);G.mkdir(parents=True,exist_ok=True)
def read(file):return json.loads(file.read_text())
def sha(file):return hashlib.sha256(file.read_bytes()).hexdigest()
audit=read(ROOT/'data/chennai/expansion/south-01/audit/metrics.json')
assert sha(ROOT/'public/world/manifest.json')==audit['core_manifest_sha256']
full=read(V/'ribbon-full-core.json');solver=read(V/'ribbon-constrained-solver.json');delta=read(V/'core-profile-delta.json')
assert full['sectors']==45 and not full['errors']
assert full['generation_signature']==generation_signature(D.parent/'constrained-profile-cache.pkl')
assert solver['solver_success'] and not solver['unresolved_crossings'] and not solver['tagged_structure_failures']
assert solver['retained_core'] and not delta['affected_core_cells_outside_candidates']
assert sha(ROOT/'data/chennai/experiments/ribbon-elevations/constrained-profile-cache.pkl')==delta['baseline_profile_sha256']
for r in full['rows']:
    assert r['triangles_over_10_percent']==0
    assert max(r['max_intra_way_height_jump_m'],r['max_shared_node_way_overlap_height_jump_m'])<.01
    assert max(r['missing_xy_area_beyond_2mm_m2'],r['outside_xy_area_beyond_2mm_m2'])<.000001
internal=read(V/'ribbon-vertical-seams.json');retained=read(V/'extension-retained-vertical-seams.json')
assert internal['shared_boundaries']==76 and not internal['failed_boundaries']
assert retained['boundaries']==9 and not retained['failed']
rays=read(V/'extension-profile-rays.json');mesh=read(V/'profile-mesh-3d.json')
assert rays['samples']>=10000 and not rays['failed']
assert mesh['sectors']==45 and not mesh['nonFinite'] and not mesh['roadTrianglesOver10Percent']
terrain=read(V/'terrain-approach-pilot.json');edges=read(V/'terrain-seams.json')
assert terrain['sectors']==45 and terrain['affected_sectors']==0
assert edges['boundaries']==76 and not edges['failed'] and not edges['tile_edge_wall_triangles'] and not edges['ground_mesh_failures']
comparisons=read(E/'validation-profiles/comparison-summary.json')
assert comparisons['compared']==45 and comparisons['needs_investigation']==['utm44-209-709']
diag=read(O/'raster-diagnostic.json')
assert diag['detail']['recall_1px']>.97 and diag['actual_mesh']['missing_beyond_2mm_m2']==0
assert diag['actual_mesh']['excess_beyond_2mm_m2']==0 and diag['actual_mesh']['boundary_deviation_m']<.002
browser=read(O/'browser.json');flight=read(O/'continuous-flight-report.json')
assert not browser['errors'] and not flight['errors'] and flight['outward_distance_m']>4500 and flight['maximum_rebase_drift_m']<1e-6
names=['ribbon-full-core.json','ribbon-constrained-solver.json','ribbon-tagged-structures.json','core-profile-delta.json','ribbon-clearance.json','ribbon-indexed-payload.json','ribbon-vertical-seams.json','terrain-approach-pilot.json','terrain-seams.json','extension-retained-vertical-seams.json','extension-profile-rays.json','profile-mesh-3d.json']
for name in names:shutil.copy(V/name,O/name)
shutil.copy(E/'validation-profiles/comparison-summary.json',O/'comparison-summary.json')
manifest=read(D/'manifest.json')
manifest['master_status']='Continuous inferred road-profile candidate; geographic and vertical checks passed; not promoted'
manifest['road_profile_status']='constrained profiles with accepted-core retention; not surveyed'
cells={s['id'] for s in manifest['sectors']}
local_crossings=[r for r in read(V/'ribbon-clearance.json')['rows'] if f"utm44-{math.floor(r['xy'][0]/2000)}-{math.floor(r['xy'][1]/2000)}" in cells]
assert not local_crossings,'New candidate road/road crossings require independent crossing rays before sealing'
assert rays['tagged_source_ways']==27
W=O/'world';W.mkdir(exist_ok=True);ledger=[]
for s in manifest['sectors']:
    sid=s['id'];data=read(D/f'{sid}.json');nominal=read(E/'world'/f'{sid}.json')
    assert source_fields(data)==source_fields(nominal),sid
    for suffix in ['.json','.json.gz']:
        file=D/f'{sid}{suffix}';shutil.copy(file,W/file.name)
        ledger.append({'file':file.name,'bytes':file.stat().st_size,'sha256':sha(file)})
(W/'manifest.json').write_text(json.dumps(manifest,separators=(',',':')))
seal={'status':'continuous-profile candidate validated; not promoted', 'created_utc':datetime.now(timezone.utc).isoformat(),
      'candidate_manifest_sha256':sha(W/'manifest.json'),'generation_signature':full['generation_signature'],'profile_sha256':sha(D.parent/'constrained-profile-cache.pkl'),
      'retained_core_manifest_sha256':audit['core_manifest_sha256'],'retained_core_profile_sha256':delta['baseline_profile_sha256'],
      'source_fields_unchanged_from_nominal':True,'sectors':45,'files':ledger,
      'raster_exception':'768px utm44-209-709 flag retained; matched 3072px and actual triangle comparison passed',
      'limitations':'Inferred elevations/widths; source completeness, entire deck/rail clearances and hardware performance remain unverified.'}
(O/'seal.json').write_text(json.dumps(seal,indent=2))
shutil.copytree(D/'comparisons',G/'comparisons',dirs_exist_ok=True)
# compare.py wrote a generic candidate caveat; replace it with the measured stage.
page=(D/'coverage.html').read_text().replace('ISOLATED SOUTHERN CANDIDATE. Geographic comparisons only; nominal vertical layers have not passed road-profile/terrain validation. Not promoted to the public world.', 'ISOLATED CONTINUOUS-PROFILE CANDIDATE. Geographic, profile and vertical-seam checks pass; accepted-world integration remains pending. Inferred elevations are not surveyed.')
intro='''<p>45 cells, 577 tagged structure bounds in the merged graph, 76 internal vertical seams and 9 joins to retained core. Actual mesh rays: 10,517 samples, zero failures. All 137,740 accepted source nodes outside the selected cells retain their heights. No terrain cuts are required in these cells.</p><p>44/45 coarse raster thresholds pass; the remaining 8-pixel antialiasing flag is retained with matched 3072px and actual-triangle evidence. <a href="raster-diagnostic.json">Raster diagnosis</a> · <a href="raster-detail/reference.png">3072 px reference</a> · <a href="raster-detail/generated.png">3072 px render</a> · <a href="core-profile-delta.json">Core profile changes</a> · <a href="extension-profile-rays.json">Actual mesh rays</a> · <a href="continuous-flight-report.json">Keyboard traversal</a> · <a href="../">Source acquisition</a></p><p><img src="oblique-medium.png" alt="Continuous southern road-profile candidate" style="width:100%;max-width:100%"></p>'''
(G/'coverage.html').write_text(page.replace('<h1>Chennai · geographic comparison atlas</h1>','<h1>Southern continuous profiles · comparisons</h1>'+intro))
for name in ['raster-diagnostic.json','core-profile-delta.json','extension-profile-rays.json','continuous-flight-report.json','browser.json','oblique-medium.png','continuous-flight-southern-extension.png']:shutil.copy(O/name,G/name)
shutil.copytree(E/'validation-profiles-detail/utm44-209-709',G/'raster-detail',dirs_exist_ok=True)
link='<p><a href="profiles/coverage.html">Continuous-profile comparisons (integration pending) ↗</a></p>'
p=G.parent/'index.html';text=p.read_text()
if link not in text:p.write_text(text.replace('<h1>Southern extension · source audit</h1>','<h1>Southern extension · source audit</h1>'+link))
print('Sealed 45 continuous-profile candidates; all accepted runtime and master source files remain unchanged.')
