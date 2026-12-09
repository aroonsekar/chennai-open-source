"""Isolated profile configs and read-only 180-cell regression assembly."""
import json,hashlib
from pipeline_scope import ROOT
read=lambda p:json.loads(p.read_text())
def main(identifier='south-02'):
 assert __import__('re').fullmatch(r'south-[0-9]{2}',identifier)
 E=ROOT/'data/chennai/experiments'/identifier;A=ROOT/'data/chennai/expansion'/identifier;base=ROOT/'public/world/manifest.json';merge=read(A/'audit/source-merge.json');assert hashlib.sha256(base.read_bytes()).hexdigest()==merge['baseline_manifest_sha256'];config=read(E/'config.json');profiles=E/'ribbon-elevations/terrain-pilot'
 for name,validation in [('profiles',E/'validation'),('detail',E/'validation-detail')]:
  validation.mkdir(exist_ok=True);(E/f'config-{name}.json').write_text(json.dumps({**config,'output':str(profiles.relative_to(ROOT)),'validation':str(validation.relative_to(ROOT))},indent=2))
 W=E/'combined-world';V=E/'combined-validation';W.mkdir(exist_ok=True);V.mkdir(exist_ok=True);old=read(base);candidate=read(profiles/'manifest.json');replacements={s['id']:s for s in candidate['sectors']};ids={s['id'] for s in old['sectors']};combined={**old,'sectors':sorted([replacements.get(s['id'],s) for s in old['sectors']]+[s for s in candidate['sectors'] if s['id'] not in ids],key=lambda s:s['id'])}
 for s in combined['sectors']:
  folder=profiles if s['id'] in replacements else ROOT/'public/world'
  for suffix in ['.json','.json.gz']:
   link=W/(s['id']+suffix)
   if link.is_symlink():link.unlink()
   elif link.exists():raise ValueError(f'Refuse to overwrite non-link {link}')
   link.symlink_to((folder/link.name).resolve())
 (W/'manifest.json').write_text(json.dumps(combined,separators=(',',':')));(E/'config-combined.json').write_text(json.dumps({**config,'output':str(W.relative_to(ROOT)),'validation':str(V.relative_to(ROOT)),'selected':[s['id'] for s in combined['sectors']]},indent=2));print('Read-only combined assembly',len(combined['sectors']),'candidate',len(replacements),'retained',len(ids-set(replacements)))
if __name__=='__main__':main()
