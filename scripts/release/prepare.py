"""Create an explicit, history-free source/runtime/GIS handoff. Never changes remotes or visibility."""
from pathlib import Path
import hashlib,json,shutil,subprocess,zipfile,datetime
ROOT=Path(__file__).resolve().parents[2]
OUT=ROOT/'artifacts/open-source'
STAGE=OUT/'staging'
def digest(raw):return hashlib.sha256(raw).hexdigest()
def files_under(base):return sorted(p for p in (ROOT/base).rglob('*') if p.is_file())
def safe(p):
 rel=p.relative_to(ROOT)
 if p.is_symlink() or any((ROOT/Path(*rel.parts[:i])).is_symlink() for i in range(1,len(rel.parts))):raise ValueError(f'Symlink not allowed: {rel}')
 if any(x in rel.parts for x in ['.git','node_modules','.venv','artifacts']):raise ValueError(f'Forbidden export path: {rel}')
 if p.suffix.lower() in ['.mov','.mp4','.pdf','.jpg','.jpeg','.pem','.key'] or p.name.startswith('.env'):raise ValueError(f'Excluded asset/config: {rel}')
 return rel.as_posix()
if any(p.is_symlink() for p in [ROOT/'artifacts',OUT,STAGE]):raise ValueError('Refusing linked output directory')
OUT.mkdir(parents=True,exist_ok=True)
# This directory is generated exclusively by this tool; refuse a linked target.
if STAGE.is_symlink():raise ValueError('Refusing linked staging directory')
if STAGE.exists():shutil.rmtree(STAGE)
STAGE.mkdir()
source={}
root_names=['README.md','CONTRIBUTING.md','LICENSE','THIRD_PARTY_NOTICES.md','DATA_SOURCES.md','package.json','package-lock.json','tsconfig.json','vite.config.ts','.nvmrc','.gitignore','index.html','play.html','roads.html','world.html','character.html','auto.html']
for name in root_names:source[name]=(ROOT/name).read_bytes()
source['README.md']=source['README.md'].replace(b'This private development repository retains historical research. **Publish the clean, history-free export into a new repository rather than changing this repository\'s visibility.**',b'This clean distribution excludes historical reference media and Git history. The original research repository remains private; this source tree is intended for a new, independent public history.')
for folder in ['src','tests','scripts','LICENSES','.github']:
 for p in files_under(folder):
  if '__pycache__' in p.parts or p.suffix=='.pyc':continue
  if p.suffix.lower() not in ['.ts','.tsx','.js','.mjs','.cjs','.py','.json','.md','.txt','.html','.css','.yml','.yaml',''] : raise ValueError(f'Unreviewed source asset: {p.relative_to(ROOT)}')
  source[safe(p)]=p.read_bytes()
for p in files_under('docs'):
 rel=p.relative_to(ROOT).as_posix()
 if p.suffix in ['.md','.json','.txt'] or rel in ['docs/images/walking.png','docs/images/roads.png']:source[safe(p)]=p.read_bytes()
source['.gitignore']+=b'\n# Data is distributed separately in the clean release\n/public/world/\n/public/licenses/\n/DATASET_MANIFEST.json\n/data/chennai/\n'
runtime={}
for p in (ROOT/'public/world').iterdir():
 if p.is_file() and p.suffix in ['.json','.gz','.geojson']:runtime[safe(p)]=p.read_bytes()
for folder in ['gameplay','road-details','inferred']:
 for p in files_under('public/world/'+folder):
  if p.suffix in ['.json','.gz','.geojson']:runtime[safe(p)]=p.read_bytes()
notice=b'''<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>Geographic research archive</title><body style="font:18px system-ui;max-width:760px;margin:60px auto;padding:20px"><h1>Research gallery not bundled</h1><p>This clean distribution includes the playable geographic dataset. Historical comparison images and third-party reference media remain in the private research archive and are not redistributed here.</p><p>See the source README and docs/VALIDATION.md for measured checks and limitations. Inspect the live geometry in the <a href="/world.html">world explorer</a>, or open the <a href="/roads.html">road review</a>.</p><p>Geographic data: <a href="https://www.openstreetmap.org/copyright">OpenStreetMap contributors</a>, ODbL-1.0. Original code is MIT; optional inferred footprints retain their separate provenance.</p><p><a href="/licenses/THIRD_PARTY_NOTICES.md">Distribution notices</a></p></body></html>'''
for p in (ROOT/'public/world').rglob('*.html'):runtime[safe(p)]=notice
# Credits accompany both the downloadable dataset and the deployed public assets.
for name in ['LICENSE','THIRD_PARTY_NOTICES.md','DATA_SOURCES.md']:
 runtime['public/licenses/'+name]=(ROOT/name).read_bytes()
for p in files_under('LICENSES'):runtime['public/licenses/'+p.relative_to(ROOT).as_posix()]=p.read_bytes()
gis={}
for p in files_under('data/chennai/master'):
 if p.suffix in ['.json','.geojson','.gz']:gis[safe(p)]=p.read_bytes()
for p in (ROOT/'data/chennai/expansion').glob('*/source/*'):
 if p.is_file() and p.suffix in ['.json','.geojson']:gis[safe(p)]=p.read_bytes()
# Metadata records source locations and licences; no photo, recording, PDF or comparison raster is exported.
for p in files_under('data/chennai/references/metadata'):
 if p.suffix in ['.json','.osm']:gis[safe(p)]=p.read_bytes()
for name in ['DATA_SOURCES.md','THIRD_PARTY_NOTICES.md','LICENSES/ODbL-1.0.txt','LICENSES/CC-BY-4.0.txt']:gis[name]=(ROOT/name).read_bytes()
for p in files_under('LICENSES'):gis[safe(p)]=p.read_bytes()
sector_count=len(json.loads(runtime['public/world/manifest.json'])['sectors'])
records=lambda contents:{name:{'bytes':len(raw),'sha256':digest(raw)} for name,raw in sorted(contents.items())}
dataset={'format':1,'snapshot':'2026-11-14T21:20:41Z','sectors':sector_count,'crs':'EPSG:32644','attribution':'© OpenStreetMap contributors; see THIRD_PARTY_NOTICES.md for optional inferred-layer terms','files':records(runtime)}
runtime['DATASET_MANIFEST.json']=(json.dumps(dataset,indent=2)+'\n').encode()
archives={}
for name,contents in [('polam-right-source.zip',source),('chennai-runtime.zip',runtime),('chennai-gis-source.zip',gis)]:
 target=OUT/name
 with zipfile.ZipFile(target,'w',compression=zipfile.ZIP_DEFLATED,compresslevel=6) as z:
  for rel,raw in sorted(contents.items()):
   info=zipfile.ZipInfo(rel,date_time=(2026,1,1,0,0,0));info.compress_type=zipfile.ZIP_DEFLATED;info.external_attr=0o100644<<16;z.writestr(info,raw)
 with zipfile.ZipFile(target) as z:
  assert z.testzip() is None
  for rel,raw in contents.items():assert digest(z.read(rel))==digest(raw)
 archives[name]={'bytes':target.stat().st_size,'sha256':digest(target.read_bytes()),'files':len(contents),'uncompressed_bytes':sum(map(len,contents.values()))}
for contents in [source,runtime]:
 for name,raw in contents.items():
  p=STAGE/name;p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(raw)
tracked=set(subprocess.check_output(['git','ls-files'],cwd=ROOT,text=True).splitlines());included=set(source)|set(runtime)|set(gis)
manifest={'generated_utc':datetime.datetime.now(datetime.timezone.utc).isoformat(),'base_commit':subprocess.check_output(['git','rev-parse','HEAD'],cwd=ROOT,text=True).strip(),'working_tree_dirty':bool(subprocess.check_output(['git','status','--porcelain'],cwd=ROOT,text=True).strip()),'history_included':False,'sectors':sector_count,'archives':archives,'source_files':records(source),'runtime_files':dataset['files'],'gis_files':records(gis),'excluded_tracked_paths':sorted(tracked-included),'exclusions':'No original Git history, recordings, screenshots/crops from Messenger, third-party photos, PDFs, credentials, raw PBF or historical candidate screenshots. Only two explicitly selected own-game screenshots are included.'}
(OUT/'release-manifest.json').write_text(json.dumps(manifest,indent=2)+'\n')
(OUT/'SHA256SUMS').write_text(''.join(f"{r['sha256']}  {name}\n"for name,r in archives.items()))
print(json.dumps({'archives':archives,'sectors':sector_count,'excluded_tracked_paths':len(tracked-included),'staging':str(STAGE)},indent=2))
