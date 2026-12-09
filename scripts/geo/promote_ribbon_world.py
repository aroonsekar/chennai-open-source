"""Install exactly the sealed candidate. Stage everything before replacing files."""
import json,hashlib,gzip,subprocess,tempfile,os,shutil
from pathlib import Path
from datetime import datetime,timezone
from derived_layers import source_fields

def sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()
def verify_hash(path,expected):
 if sha(path)!=expected:raise ValueError('Sealed artifact changed: '+str(path))
def verify_sources(base,candidate):
 if source_fields(base)!=source_fields(candidate):raise ValueError('Original geographic fields changed')

def main():
 R=Path(__file__).resolve().parents[2];V=R/'data/chennai/validation';D=R/'data/chennai/experiments/ribbon-elevations/terrain-pilot';O=R/'public/world';seal_path=V/'ribbon-promotion-candidate.json';seal=json.load(open(seal_path));manifest=json.load(open(D/'manifest.json'))
 verify_hash(D/'manifest.json',seal['candidate_manifest_sha256'])
 for name,checksum in seal['reports'].items():verify_hash(V/name,checksum)
 records={r['id']:r for r in seal['sectors']}
 if len(records)!=117 or set(records)!={s['id'] for s in manifest['sectors']}:raise ValueError('Incomplete candidate manifest')
 before_commit=subprocess.check_output(['git','rev-parse','HEAD'],cwd=R,text=True).strip();raw=compressed=0
 with tempfile.TemporaryDirectory(prefix='world-promotion-',dir=R/'data/chennai/experiments') as stage:
  stage=Path(stage)
  for s in manifest['sectors']:
   name=s['id']+'.json';p=D/name;verify_hash(p,records[s['id']]['sha256']);data=p.read_bytes();verify_sources(json.load(open(O/name)),json.loads(data));packed=gzip.compress(data,compresslevel=9,mtime=0)
   (stage/name).write_bytes(data);(stage/(name+'.gz')).write_bytes(packed);s['bytes']=len(data);s['compressedBytes']=len(packed);raw+=len(data);compressed+=len(packed)
  manifest['transfer']={'raw_sector_bytes':raw,'gzip_sector_bytes':compressed,'reduction_percent':100*(1-compressed/raw)}
  manifest['road_elevations']={'status':'validated inferred visual profiles','source':'OSM topology and bridge/tunnel ordering; no surveyed DEM','candidate_sha256':sha(seal_path),'centreline_grade_limit':.06,'crossing_diagnostic_clearance_m':3,'limitations':seal['limitations']}
  (stage/'manifest.json').write_text(json.dumps(manifest,separators=(',',':')))
  archive=V/'nominal-layer-checkpoint';archive.mkdir(exist_ok=True)
  for name in ['mesh-3d.json','comparison-summary.json','browser/report.json','browser/performance-report.json','browser/stress-report.json']:
   dest=archive/name;dest.parent.mkdir(parents=True,exist_ok=True)
   if not dest.exists():shutil.copy2(V/name,dest)
  # Every input, report and staged payload has passed before any runtime write.
  for s in manifest['sectors']:
   for suffix in ['.json','.json.gz']:os.replace(stage/(s['id']+suffix),O/(s['id']+suffix))
  os.replace(stage/'manifest.json',O/'manifest.json')
 report={'status':'enabled in public/world; browser regression pending','date':datetime.now(timezone.utc).isoformat(),'previous_checkpoint_commit':before_commit,'candidate_seal_sha256':sha(seal_path),'manifest_sha256':sha(O/'manifest.json'),'sectors':len(records),'source_fields_unchanged':True,'raw_bytes':raw,'gzip_bytes':compressed,'limitations':seal['limitations']}
 (V/'ribbon-promotion.json').write_text(json.dumps(report,indent=2));print(json.dumps(report,indent=2))
if __name__=='__main__':main()
