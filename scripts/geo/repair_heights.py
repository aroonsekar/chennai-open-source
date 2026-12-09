"""Re-apply height policy without rerunning unchanged horizontal geometry."""
import json
from pathlib import Path
from collections import Counter
from parameters import building_height
root=Path('public/world');val=Path('data/chennai/validation');lookup={f['id']:f['properties'] for f in json.load(open('data/chennai/master/buildings.geojson'))['features']};manifest=json.loads((root/'manifest.json').read_text());summary=json.loads((val/'summary.json').read_text());counts=Counter();changed=0
for info in manifest['sectors']:
 f=root/(info['id']+'.json');d=json.loads(f.read_text());local=Counter();ids=set()
 for b in d['buildings']:
  h,source=building_height(lookup[b['id']]);changed+=b['height']!=h;b['height']=h;b['height_source']=source
  if b['id'] not in ids:local[source]+=1;ids.add(b['id'])
 counts.update(local);f.write_text(json.dumps(d,separators=(',',':')));info['bytes']=f.stat().st_size
 metric=val/info['id']/'metrics.json';r=json.loads(metric.read_text());r['height_tag']=local['height tag']+local['levels-inferred'];r['height_inferred']=local['type-inferred'];r['height_provenance_counts']=dict(local);metric.write_text(json.dumps(r,indent=2))
 for old in summary['per_sector']:
  if old['id']==info['id']:old.update({k:r[k] for k in ['height_tag','height_inferred','height_provenance_counts']})
(root/'manifest.json').write_text(json.dumps(manifest,separators=(',',':')));summary['generated_bytes']=sum(s['bytes'] for s in manifest['sectors']);summary['height_repair']={'changed_parts':changed,'provenance_counts':dict(counts),'reason':'regex module was accidentally shadowed by rebuilt geometry variable; extracted parameters and added regression tests'};(val/'summary.json').write_text(json.dumps(summary,indent=2));print(summary['height_repair'])
