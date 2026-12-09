"""Deterministic compressed runtime payloads; retain raw sector JSON for inspection."""
import gzip,json
from pathlib import Path
from pipeline_scope import settings
root=settings()['output'];manifest=json.loads((root/'manifest.json').read_text());raw=compressed=0
for s in manifest['sectors']:
 data=(root/(s['id']+'.json')).read_bytes();packed=gzip.compress(data,compresslevel=9,mtime=0);(root/(s['id']+'.json.gz')).write_bytes(packed);s['compressedBytes']=len(packed);s['bytes']=len(data);raw+=len(data);compressed+=len(packed)
manifest['transfer']={'raw_sector_bytes':raw,'gzip_sector_bytes':compressed,'reduction_percent':100*(1-compressed/raw)};(root/'manifest.json').write_text(json.dumps(manifest,separators=(',',':')));print(manifest['transfer'])
