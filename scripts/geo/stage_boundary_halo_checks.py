"""Reproducible candidate configs and read-only combined runtime assembly.
Never package or regenerate coverage through the combined payload symlinks.
"""
import hashlib,json,shutil
from pathlib import Path
from pipeline_scope import ROOT

def main():
 E=ROOT/'data/chennai/experiments/boundary-halo-01';A=ROOT/'data/chennai/expansion/boundary-halo-01';merge=json.loads((A/'audit/source-merge.json').read_text());base=ROOT/'public/world/manifest.json'
 assert hashlib.sha256(base.read_bytes()).hexdigest()==merge['baseline_manifest_sha256']
 config=json.loads((E/'config.json').read_text());profiles=E/'ribbon-elevations/terrain-pilot'
 for name,output,validation in [('profiles',profiles,E/'validation'),('detail',profiles,E/'validation-detail'),('replay',E/'replay-world',E/'replay-validation')]:
  c={**config,'output':str(output.relative_to(ROOT)),'validation':str(validation.relative_to(ROOT))};(E/f'config-{name}.json').write_text(json.dumps(c,indent=2))
 detail=E/'validation-detail/utm44-209-709';detail.mkdir(parents=True,exist_ok=True)
 for name in ['reference.json','metrics.json']:
  if not (detail/name).exists():shutil.copy(E/'validation/utm44-209-709'/name,detail/name)
 W=E/'combined-world';V=E/'combined-validation';W.mkdir(exist_ok=True);V.mkdir(exist_ok=True);old=json.loads(base.read_text());candidate=json.loads((profiles/'manifest.json').read_text());replacements={s['id']:s for s in candidate['sectors']}
 combined={**old,'sectors':[replacements.get(s['id'],s) for s in old['sectors']]}
 for s in combined['sectors']:
  folder=profiles if s['id'] in replacements else ROOT/'public/world'
  for suffix in ['.json','.json.gz']:
   link=W/(s['id']+suffix)
   if link.is_symlink():link.unlink()
   elif link.exists():raise ValueError(f'Refusing to overwrite non-link {link}')
   link.symlink_to((folder/link.name).resolve())
 (W/'manifest.json').write_text(json.dumps(combined,separators=(',',':')))
 (E/'config-combined.json').write_text(json.dumps({**config,'output':str(W.relative_to(ROOT)),'validation':str(V.relative_to(ROOT)),'selected':[s['id'] for s in combined['sectors']]},indent=2))
 print('Staged configs and 153-cell read-only assembly; 149 retained / 4 candidate payloads')
if __name__=='__main__':main()
