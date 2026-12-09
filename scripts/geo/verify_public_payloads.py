"""Check the actual production preview responses against sealed source bytes."""
import json,hashlib,gzip
from pathlib import Path
from urllib.request import urlopen
from datetime import datetime,timezone
R=Path(__file__).resolve().parents[2];V=R/'data/chennai/validation';O=R/'public/world';base='http://127.0.0.1:5175/world/'
def sha(data):return hashlib.sha256(data).hexdigest()
seal=json.load(open(V/'ribbon-promotion-candidate.json'));expected={s['id']:s for s in seal['sectors']}
with urlopen(base+'manifest.json',timeout=30) as response:raw=response.read()
if sha(raw)!=sha((O/'manifest.json').read_bytes()):raise RuntimeError('Production manifest differs from public source')
manifest=json.loads(raw);rows=[]
for sector in manifest['sectors']:
 id=sector['id']
 with urlopen(base+id+'.json.gz',timeout=30) as response:wire=response.read()
 data=gzip.decompress(wire) if wire[:2]==b'\x1f\x8b' else wire
 if sha(data)!=expected[id]['sha256']:raise RuntimeError('Production payload differs from sealed geometry: '+id)
 if sha((O/(id+'.json')).read_bytes())!=expected[id]['sha256']:raise RuntimeError('Public raw data changed: '+id)
 rows.append({'id':id,'response_bytes':len(wire),'decoded_bytes':len(data),'sha256':sha(data)})
report={'status':'all production payloads match sealed geometry','date':datetime.now(timezone.utc).isoformat(),'sectors':len(rows),'manifest_sha256':sha(raw),'response_bytes':sum(r['response_bytes'] for r in rows),'decoded_bytes':sum(r['decoded_bytes'] for r in rows),'rows':rows,'note':'HTTP requests to the Cloud production preview, no browser route overrides. The loop checks every sector; normal startup streams only nearby cells. Timing is not benchmarked.'}
(V/'public-payload-checks.json').write_text(json.dumps(report,indent=2));print(json.dumps({k:v for k,v in report.items() if k!='rows'},indent=2))
