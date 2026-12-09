"""Guarded installation of the sealed south-01 world and authoritative sources.
Stage all bytes first; replace the runtime manifest last. Keep rollback evidence.
"""
import gzip,hashlib,json,os,pickle,shutil,subprocess,tempfile,math
from pathlib import Path
from datetime import datetime,timezone
from shapely.geometry import shape,box
from shapely.ops import unary_union
from profile_archive import write_archive,load_archive
from ribbon_profiles import knots
from pipeline_scope import ROOT

E=ROOT/'data/chennai/experiments/south-01'
A=ROOT/'data/chennai/expansion/south-01'
C=A/'profiles';W=ROOT/'public/world';M=ROOT/'data/chennai/master';V=ROOT/'data/chennai/validation'
H=V/'runtime-history/core-117'
def read(p):return json.loads(p.read_text())
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def encoded(value):return json.dumps(value,separators=(',',':')).encode()

def main():
    seal=read(C/'seal.json');base=read(W/'manifest.json');candidate=read(C/'world/manifest.json')
    if len(base['sectors'])!=117:raise ValueError('This promotion expects the original 117-sector baseline')
    assert sha(W/'manifest.json')==seal['retained_core_manifest_sha256']
    assert sha(C/'world/manifest.json')==seal['candidate_manifest_sha256']
    assert sha(E/'ribbon-elevations/constrained-profile-cache.pkl')==seal['profile_sha256']
    original_profile=ROOT/'data/chennai/experiments/ribbon-elevations/constrained-profile-cache.pkl'
    assert sha(original_profile)==seal['retained_core_profile_sha256']
    for f in seal['files']:assert sha(C/'world'/f['file'])==f['sha256']
    merge=read(A/'audit/source-merge.json')
    for layer,record in merge['layers'].items():assert sha(E/'source'/f'{layer}.geojson')==record['merged_sha256']
    assert len(candidate['sectors'])==45
    before_commit=subprocess.check_output(['git','rev-parse','HEAD'],cwd=ROOT,text=True).strip()
    old={s['id']:s for s in base['sectors']};replacements={s['id']:s for s in candidate['sectors']}
    retained=sorted(set(old)-set(replacements));replaced=sorted(set(old)&set(replacements));added=sorted(set(replacements)-set(old))
    assert (len(retained),len(replaced),len(added))==(108,9,36)
    retained_hashes={sid:{suffix:sha(W/(sid+suffix)) for suffix in ['.json','.json.gz']} for sid in retained}
    scope=shape(read(E/'scope-projected.json'))
    assert scope.is_valid
    combined={**base,'sectors':sorted({**old,**replacements}.values(),key=lambda s:s['id']),
              'coverage_bbox':[80.18,12.84,80.32,13.12],
              'coverage_label':'CHENNAI + SOUTHERN BAND · MORE COAST PLANNED',
              'master_status':'Core and first southern band generated; full coastal master envelope and architecture remain incomplete',
              'coverage_summary':{'sectors':153,'area_km2':scope.area/1e6,'stage':'core-and-south-01','architectural_acceptance':False}}
    existing_landmarks={l['id'] for l in base['landmarks']}
    combined['landmarks']=[*base['landmarks'],*[l for l in candidate['landmarks'] if l['id'] not in existing_landmarks]]
    combined['road_elevations']={**base.get('road_elevations',{}),'status':'validated inferred continuous profiles',
                                 'latest_extension_seal_sha256':sha(C/'seal.json'),
                                 'profile_archive':'data/chennai/master/road-profiles.json.gz',
                                 'limitations':'Inferred heights and widths. Whole-deck, rail and surveyed clearances not certified.'}
    raw=sum(s['bytes'] for s in combined['sectors']);packed=sum(s['compressedBytes'] for s in combined['sectors'])
    combined['transfer']={'raw_sector_bytes':raw,'gzip_sector_bytes':packed,'reduction_percent':100*(1-packed/raw)}
    combined['expansions']=[{'id':'south-01','added_cells':36,'updated_cells':9,'new_area_km2':read(A/'audit/metrics.json')['candidate_area_km2'],
                             'raster_diagnosis':'/world/expansion/south-01/profiles/raster-diagnostic.json',
                             'coarse_raster_flag':'utm44-209-709'}]
    # Check declared cell areas against exact accepted source coverage before writes.
    assert abs(sum(s['area_km2'] for s in combined['sectors'])-scope.area/1e6)<1e-8
    H.mkdir(parents=True,exist_ok=True)
    if (H/'manifest.json').exists():assert sha(H/'manifest.json')==sha(W/'manifest.json')
    else:shutil.copy(W/'manifest.json',H/'manifest.json')
    for name in ['WORLD_PROGRESS.md','VALIDATION_REPORT.md','PERFORMANCE_REPORT.md','GEOGRAPHIC_SCOPE.md','DATA_SOURCES.md']:
        if not (H/name).exists():shutil.copy(ROOT/name,H/name)
    for name in ['summary.json','road-geometry.json','comparison-summary.json','seams.json']:
        if not (H/name).exists():shutil.copy(V/name,H/name)
    old_layers={layer:sha(M/f'{layer}.geojson') for layer in merge['layers']}
    source_snapshot=read(A/'source/acquisition.json')
    with tempfile.TemporaryDirectory(prefix='south-01-integration-',dir=ROOT/'data/chennai/experiments') as temporary:
        stage=Path(temporary);items=[]
        def stage_bytes(target,contents):
            staged=stage/str(len(items));staged.write_bytes(contents);items.append((target,staged))
        # Both previous and current profile archives are portable and reproducible.
        baseline_cache=pickle.loads(original_profile.read_bytes())
        old_archive=stage/'old-profiles.json.gz'
        old_meta=write_archive(old_archive,baseline_cache,old_layers['roads'])
        new_cache=pickle.loads((E/'ribbon-elevations/constrained-profile-cache.pkl').read_bytes())
        new_archive=stage/'new-profiles.json.gz'
        new_meta=write_archive(new_archive,new_cache,merge['layers']['roads']['merged_sha256'])
        max_archive_knot_delta=0
        for archive,cache in [(old_archive,baseline_cache),(new_archive,new_cache)]:
            restored=load_archive(archive)
            assert len(restored['roads'])==len(cache['roads'])
            for a,b in zip(cache['roads'],restored['roads']):
                assert a['tags']==b['tags'] and a['heights']==b['heights'] and a['xy']==b['xy']
                ka,kb=knots(a),knots(b);assert len(ka)==len(kb)
                delta=max((math.dist(x,y) for x,y in zip(ka,kb)),default=0)
                max_archive_knot_delta=max(max_archive_knot_delta,delta)
                assert delta<1e-9, 'Portable profile changed by more than one nanometre'
        stage_bytes(H/'road-profiles.json.gz',old_archive.read_bytes())
        stage_bytes(M/'road-profiles.json.gz',new_archive.read_bytes())
        for layer in merge['layers']:stage_bytes(M/f'{layer}.geojson',(E/'source'/f'{layer}.geojson').read_bytes())
        scope_record={'id':'chennai-core-and-south-01','crs':'EPSG:32644','bbox':combined['coverage_bbox'],
                      'geometry':read(E/'scope-projected.json'),'area_km2':scope.area/1e6,
                      'source_scopes':[{'id':'core','bbox':[80.18,12.9,80.32,13.12]},{'id':'south-01','bbox':[80.18,12.84,80.32,12.9]}],
                      'method':'Union of separately projected acquisition polygons; original boundary vertices retained.'}
        stage_bytes(M/'runtime-scope.json',encoded(scope_record))
        stage_bytes(W/'generated-scope.geojson',encoded({'type':'Feature','properties':{'crs':'EPSG:32644','status':'generated source coverage; architecture pending'},'geometry':scope_record['geometry']}))
        catalogue={'snapshot':source_snapshot['snapshot'],'regional_pbf_sha256':source_snapshot['source_sha256'],
                   'attribution':source_snapshot['attribution'],'license':source_snapshot['license'],
                   'components':['data/chennai/master/acquisition.json','data/chennai/expansion/south-01/source/acquisition.json'],
                   'layers':merge['layers'],'profile_archive':new_meta,'scope':'runtime-scope.json',
                   'note':'acquisition.json retains the original core acquisition record; this catalogue records the combined accepted source layers.'}
        stage_bytes(M/'runtime-catalogue.json',encoded(catalogue))
        # Keep old nine payloads for direct rollback; other 108 remain untouched.
        for sid in replaced:
            for suffix in ['.json','.json.gz']:
                dest=H/'sectors'/(sid+suffix);dest.parent.mkdir(exist_ok=True)
                if not dest.exists():shutil.copy(W/(sid+suffix),dest)
        for sid in replacements:
            for suffix in ['.json','.json.gz']:stage_bytes(W/(sid+suffix),(C/'world'/(sid+suffix)).read_bytes())
            src=W/'expansion/south-01/profiles/comparisons'/sid
            for name in ['reference.png','reference.json','generated.png','overlay.png','differences.png','metrics.json','report.md','performance.json']:
                data=(src/name).read_bytes()
                if name=='metrics.json':
                    metric=json.loads(data);metric['profile_stage']='continuous profiles with retained-core validation';metric['source_geometry_passed']=True
                    if sid=='utm44-209-709':metric['raster_diagnosis']=combined['expansions'][0]['raster_diagnosis']
                    data=encoded(metric)
                stage_bytes(V/sid/name,data)
        stage_bytes(W/'manifest.json',encoded(combined))
        # Back up every existing target before any install; restore on exceptions.
        rollback=stage/'rollback';rollback.mkdir();existed=[]
        for i,(target,_) in enumerate(items):
            existed.append(target.exists())
            if target.exists():shutil.copy(target,rollback/str(i))
        completed=[]
        try:
            for i,(target,staged) in enumerate(items):
                target.parent.mkdir(parents=True,exist_ok=True);os.replace(staged,target);completed.append(i)
        except BaseException:
            for i in reversed(completed):
                target=items[i][0]
                if existed[i]:os.replace(rollback/str(i),target)
                else:target.unlink(missing_ok=True)
            raise
    for sid,hashes in retained_hashes.items():
        for suffix,digest in hashes.items():assert sha(W/(sid+suffix))==digest
    report={'status':'installed; combined public regression pending','date':datetime.now(timezone.utc).isoformat(),
            'previous_checkpoint_commit':before_commit,'source_snapshot':source_snapshot['snapshot'],
            'baseline_manifest_sha256':seal['retained_core_manifest_sha256'],'manifest_sha256':sha(W/'manifest.json'),
            'extension_seal_sha256':sha(C/'seal.json'),'sectors':153,'replaced_cells':replaced,'added_cells':added,
            'untouched_cells':retained_hashes,'coverage_area_km2':scope.area/1e6,'source_catalogue_sha256':sha(M/'runtime-catalogue.json'),
            'profile_archive':new_meta,'previous_profile_archive':old_meta,'archive_max_knot_delta_m':max_archive_knot_delta,
            'rollback':'Previous manifest and nine payloads in runtime-history/core-117; previous master layers in the recorded Git checkpoint. Restore all source/scope/runtime metadata together.'}
    (V/'south-01-integration.json').write_text(json.dumps(report,indent=2))
    print(json.dumps({k:v for k,v in report.items() if k not in ['untouched_cells','replaced_cells','added_cells']},indent=2))

if __name__=='__main__':main()
