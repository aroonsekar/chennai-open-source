"""Pack the isolated validated dataset; preserve exact ordered XYZ triangles."""
import json,gzip,time
from pathlib import Path
from mesh_encoding import pack,digest
from pipeline_scope import profile_settings
R=Path(__file__).resolve().parents[2];CONFIG=profile_settings();D=CONFIG['experiment']/'constrained';V=CONFIG['validation'];manifest=json.load(open(D/'manifest.json'));rows=[];start=time.time()
for sector in manifest['sectors']:
 path=D/(sector['id']+'.json');before=path.read_bytes();data=json.loads(before);original=[digest(m) for m in data['roadMesh']];data['roadMesh']=[pack(m) for m in data['roadMesh']];encoded=json.dumps(data,separators=(',',':')).encode();after=[digest(m) for m in data['roadMesh']]
 if original!=after:raise RuntimeError('Geometry identity failure: '+sector['id'])
 path.write_bytes(encoded);sector['bytes']=len(encoded);sector.pop('compressedBytes',None)
 rows.append({'id':sector['id'],'raw_before':len(before),'raw_after':len(encoded),'gzip_before':len(gzip.compress(before,mtime=0)),'gzip_after':len(gzip.compress(encoded,mtime=0)),'ordered_triangle_sha256':after,'identical_coordinates':True})
manifest['road_mesh_encoding']='indexed exact XYZ; expanded before face-normal calculation';(D/'manifest.json').write_text(json.dumps(manifest,separators=(',',':')))
report={'sectors':len(rows),'identical_triangle_streams':all(r['identical_coordinates'] for r in rows),'raw_before':sum(r['raw_before'] for r in rows),'raw_after':sum(r['raw_after'] for r in rows),'gzip_before':sum(r['gzip_before'] for r in rows),'gzip_after':sum(r['gzip_after'] for r in rows),'seconds':time.time()-start,'note':'Exact coordinate deduplication, no simplification. Hashes cover ordered expanded float64 XYZ, normalizing signed zero. Accepted world data is untouched.','rows':rows}
(V/'ribbon-indexed-payload.json').write_text(json.dumps(report,indent=2));print(json.dumps({k:v for k,v in report.items() if k!='rows'},indent=2))
