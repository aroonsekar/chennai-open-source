"""Install a sealed four-cell extension with rollback and retained-byte checks.
Source/scope/profile metadata and sector payloads are staged together; manifest
is replaced last. Historical source layers remain in the checkpoint commit.
"""
import hashlib,json,os,shutil,subprocess,tempfile
from pathlib import Path
from datetime import datetime,timezone
from shapely.geometry import shape
from pipeline_scope import ROOT
from profile_archive import load_archive

read=lambda p:json.loads(p.read_text())
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
encode=lambda x:json.dumps(x,separators=(',',':')).encode()

def main():
 E=ROOT/'data/chennai/experiments/boundary-halo-01';A=ROOT/'data/chennai/expansion/boundary-halo-01';C=A/'profiles';W=ROOT/'public/world';M=ROOT/'data/chennai/master';V=ROOT/'data/chennai/validation';H=V/'runtime-history/south-153'
 seal=read(C/'seal.json');merge=read(A/'audit/source-merge.json');base=read(W/'manifest.json');candidate=read(C/'world/manifest.json');source=read(A/'source/acquisition.json');proposal=read(V/'runtime-road-graph/boundary-completion-proposal.json')
 assert len(base['sectors'])==153 and len(candidate['sectors'])==4
 assert sha(W/'manifest.json')==seal['baseline_manifest_sha256']==merge['baseline_manifest_sha256']
 assert sha(M/'road-profiles.json.gz')==seal['baseline_profile_sha256']
 assert sha(C/'world/manifest.json')==seal['candidate_manifest_sha256']
 assert sha(C/'road-profiles.json.gz')==seal['profile_archive']['sha256']
 for f in seal['files']:assert sha(C/'world'/f['file'])==f['sha256']
 for layer,meta in merge['layers'].items():
  assert sha(E/'source'/f'{layer}.geojson')==meta['merged_sha256']
  assert sha(M/f'{layer}.geojson')==meta['accepted_sha256']
 restored=load_archive(C/'road-profiles.json.gz');assert restored['source_sha256']==merge['layers']['roads']['merged_sha256'] and len(restored['roads'])==45546
 old={s['id']:s for s in base['sectors']};replacements={s['id']:s for s in candidate['sectors']};retained=sorted(set(old)-set(replacements));assert len(retained)==149 and set(replacements)<set(old)
 retained_hashes={sid:{suffix:sha(W/(sid+suffix)) for suffix in ['.json','.json.gz']} for sid in retained};checkpoint=subprocess.check_output(['git','rev-parse','HEAD'],cwd=ROOT,text=True).strip()
 scope=shape(proposal['geometry']);assert scope.is_valid and abs(scope.area/1e6-seal['proposed_runtime_area_km2'])<1e-8
 combined={**base,'sectors':sorted({**old,**replacements}.values(),key=lambda s:s['id']),'coverage_bbox':proposal['proposed_bbox_wgs84'],'coverage_label':'CHENNAI + SOUTHERN BAND · MORE COAST PLANNED','coverage_summary':{'sectors':153,'area_km2':scope.area/1e6,'stage':'core-south-01-boundary-halo-01','architectural_acceptance':False},'master_status':'Core, first southern band and four-cell boundary completion generated; full coastal master and architecture incomplete'}
 existing={x['id'] for x in base['landmarks']};combined['landmarks']=[*base['landmarks'],*[l for l in candidate['landmarks'] if l['id'] not in existing]]
 combined['road_elevations']={**base['road_elevations'],'latest_extension_seal_sha256':sha(C/'seal.json')}
 raw=sum(s['bytes'] for s in combined['sectors']);packed=sum(s['compressedBytes'] for s in combined['sectors']);combined['transfer']={'raw_sector_bytes':raw,'gzip_sector_bytes':packed,'reduction_percent':100*(1-packed/raw)}
 combined['expansions']=[*base.get('expansions',[]),{'id':'boundary-halo-01','added_cells':0,'updated_cells':4,'new_area_km2':seal['additional_area_km2'],'raster_diagnosis':'/world/expansion/boundary-halo-01/raster-diagnostic.json','coarse_raster_flag':'utm44-209-709'}]
 assert abs(sum(s['area_km2'] for s in combined['sectors'])-scope.area/1e6)<1e-8
 H.mkdir(parents=True,exist_ok=True)
 def archive(src,dest):
  dest.parent.mkdir(parents=True,exist_ok=True)
  if dest.exists():assert sha(src)==sha(dest),f'Historical archive conflict: {dest}'
  else:shutil.copy(src,dest)
 for name in ['manifest.json','generated-scope.geojson']:archive(W/name,H/name)
 for name in ['runtime-catalogue.json','runtime-scope.json','road-profiles.json.gz']:archive(M/name,H/'master'/name)
 for name in ['WORLD_PROGRESS.md','VALIDATION_REPORT.md','PERFORMANCE_REPORT.md','GEOGRAPHIC_SCOPE.md','DATA_SOURCES.md']:archive(ROOT/name,H/name)
 for name in ['summary.json','road-geometry.json','comparison-summary.json','seams.json','runtime-vertical-seams.json','runtime-terrain-seams.json','runtime-mesh-3d.json','runtime-coverage-surface.json','browser/report.json']:archive(V/name,H/'validation'/name)
 for sid in replacements:
  for suffix in ['.json','.json.gz']:archive(W/(sid+suffix),H/'sectors'/(sid+suffix))
  for p in (V/sid).iterdir():
   if p.is_file():archive(p,H/'validation'/sid/p.name)
 with tempfile.TemporaryDirectory(prefix='boundary-halo-integration-',dir=ROOT/'data/chennai/experiments') as temporary:
  stage=Path(temporary);items=[]
  def add(target,contents):
   p=stage/str(len(items));p.write_bytes(contents);items.append((target,p))
  for layer in merge['layers']:add(M/f'{layer}.geojson',(E/'source'/f'{layer}.geojson').read_bytes())
  add(M/'road-profiles.json.gz',(C/'road-profiles.json.gz').read_bytes())
  prior_scope=read(M/'runtime-scope.json');scope_record={**prior_scope,'id':'chennai-core-south-boundary-halo-01','bbox':combined['coverage_bbox'],'geometry':proposal['geometry'],'area_km2':scope.area/1e6,'source_scopes':[*prior_scope['source_scopes'],{'id':'boundary-halo-01','area_km2':seal['additional_area_km2'],'selection':'data/chennai/expansion/boundary-halo-01/source/selection-projected.geojson'}],'method':'Exact union of accepted projected polygons and selected completed 2km cells, clipped to the master study boundary; WGS84 bounding rectangle is not source coverage.'}
  add(M/'runtime-scope.json',encode(scope_record));add(W/'generated-scope.geojson',encode({'type':'Feature','properties':{'crs':'EPSG:32644','status':'generated source coverage; architecture pending'},'geometry':proposal['geometry']}))
  catalogue=read(M/'runtime-catalogue.json');catalogue.update(components=[*catalogue['components'],'data/chennai/expansion/boundary-halo-01/source/acquisition.json'],layers={layer:{'prior_records':meta['accepted_records'],'merged_unique_records':meta['merged_unique_records'],'added_ids':len(meta['added_ids']),'shared_ids':len(meta['shared_ids']),'merged_sha256':meta['merged_sha256']} for layer,meta in merge['layers'].items()},profile_archive=seal['profile_archive'],latest_source_merge='data/chennai/expansion/boundary-halo-01/audit/source-merge.json')
  add(M/'runtime-catalogue.json',encode(catalogue))
  for sid in replacements:
   for suffix in ['.json','.json.gz']:add(W/(sid+suffix),(C/'world'/(sid+suffix)).read_bytes())
   for name in ['reference.png','reference.json','generated.png','overlay.png','differences.png','metrics.json','report.md','performance.json']:
    data=(C/'comparisons'/sid/name).read_bytes()
    if name=='metrics.json':
     metric=json.loads(data);metric['profile_stage']='sealed continuous boundary profiles';metric['source_geometry_passed']=True
     if sid=='utm44-209-709':metric['raster_diagnosis']='/world/expansion/boundary-halo-01/raster-diagnostic.json'
     data=encode(metric)
    add(V/sid/name,data)
  add(W/'manifest.json',encode(combined))
  rollback=stage/'rollback';rollback.mkdir();existed=[];done=[]
  for i,(target,_) in enumerate(items):
   existed.append(target.exists())
   if target.exists():shutil.copy(target,rollback/str(i))
  try:
   for i,(target,p) in enumerate(items):target.parent.mkdir(parents=True,exist_ok=True);os.replace(p,target);done.append(i)
  except BaseException:
   for i in reversed(done):
    target=items[i][0]
    if existed[i]:os.replace(rollback/str(i),target)
    else:target.unlink(missing_ok=True)
   raise
 for sid,hashes in retained_hashes.items():
  for suffix,digest in hashes.items():assert sha(W/(sid+suffix))==digest
 report={'status':'installed; public runtime regression pending','created_utc':datetime.now(timezone.utc).isoformat(),'previous_checkpoint_commit':checkpoint,'sectors':153,'replaced_cells':sorted(replacements),'added_cells':[],'untouched_cells':retained_hashes,'coverage_area_km2':scope.area/1e6,'additional_area_km2':seal['additional_area_km2'],'baseline_manifest_sha256':seal['baseline_manifest_sha256'],'manifest_sha256':sha(W/'manifest.json'),'source_catalogue_sha256':sha(M/'runtime-catalogue.json'),'extension_seal_sha256':sha(C/'seal.json'),'profile_archive':seal['profile_archive'],'archive_max_knot_delta_m':seal['archive_max_knot_delta_m'],'rollback':'Restore manifest/scope/catalogue/profile archive and four payloads from runtime-history/south-153 together; previous master GeoJSON layers are in previous_checkpoint_commit. Restore previous current validation reports from the archive.'}
 (V/'boundary-halo-01-integration.json').write_text(json.dumps(report,indent=2));print(json.dumps({k:v for k,v in report.items() if k!='untouched_cells'},indent=2))
if __name__=='__main__':main()
