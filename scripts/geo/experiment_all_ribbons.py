"""Generate the complete core into an isolated directory; never publish it."""
import json,subprocess,sys,os,time
from concurrent.futures import ThreadPoolExecutor,as_completed
from pathlib import Path
from ribbon_geometry import generation_signature
from pipeline_scope import profile_settings
R=Path(__file__).resolve().parents[2];CONFIG=profile_settings();E=CONFIG['experiment']/'constrained';E.mkdir(parents=True,exist_ok=True);V=CONFIG['validation'];manifest=json.load(open(CONFIG['output']/'manifest.json'));start=time.time();rows=[];errors=[]
signature=generation_signature(E.parent/'constrained-profile-cache.pkl')
def generate(sector):
 id=sector['id'];log=E/(id+'.log');cached=E/(id+'-report.json')
 # Resume only the unchanged current generation pass. Call without --resume
 # after source/profile/geometry changes to regenerate every sector.
 if '--resume' in sys.argv and cached.exists():
  p=json.load(open(cached))
  current=json.load(open(V/'ribbon-constrained-solver.json'))
  if p['source_profile']==current and p.get('generation_signature')==signature:return id,p,None
 with log.open('w') as out:
  result=subprocess.run([sys.executable,str(R/'scripts/geo/experiment_ribbon_roads.py'),id],cwd=R,env={**os.environ,'RIBBON_CONSTRAINED':'1','RIBBON_BATCH':'1'},stdout=out,stderr=subprocess.STDOUT)
 if result.returncode:return id,None,{'sector':id,'code':result.returncode,'log':str(log.relative_to(R))}
 return id,json.load(open(cached)),None
with ThreadPoolExecutor(max_workers=3) as pool:
 jobs=[pool.submit(generate,sector) for sector in manifest['sectors']]
 for index,future in enumerate(as_completed(jobs)):
  id,p,error=future.result()
  if error:errors.append(error)
  else:rows.append({k:p[k] for k in ['sector','triangles','max_triangle_slope','triangles_over_10_percent','max_intra_way_height_jump_m','max_shared_node_way_overlap_height_jump_m','external_boundary_hausdorff_m','missing_xy_area_beyond_2mm_m2','outside_xy_area_beyond_2mm_m2']})
  print(index+1,len(manifest['sectors']),id,'failed' if error else 'generated',flush=True)
rows.sort(key=lambda r:r['sector'])
report={'status':'experimental; full-core evidence only, not promotion','sectors':len(rows),'errors':errors,'rows':rows,'seconds':time.time()-start,'generation_signature':signature}
(V/'ribbon-full-core.json').write_text(json.dumps(report,indent=2))
if errors:raise RuntimeError(f'{len(errors)} failed sectors; see retained logs')
for s in manifest['sectors']:s.pop('compressedBytes',None);s['bytes']=(E/(s['id']+'.json')).stat().st_size
(E/'manifest.json').write_text(json.dumps(manifest,separators=(',',':')))
print('Full isolated core generated',len(rows),'in',round(time.time()-start,2),'s',flush=True)
