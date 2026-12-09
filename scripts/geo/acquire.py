"""Download public Geofabrik data with checksum validation; retain date and final URL."""
import requests,hashlib,json,datetime
from pathlib import Path
root=Path(__file__).resolve().parents[2]/'data/chennai/raw';root.mkdir(parents=True,exist_ok=True)
url='https://download.geofabrik.de/asia/india/southern-zone-latest.osm.pbf'
target=root/'southern-zone.osm.pbf'
if target.exists():print('Source already exists. Keeping the previous snapshot; remove it explicitly to acquire a different one.');raise SystemExit(0)
with requests.get(url,stream=True,timeout=60,headers={'User-Agent':'PolamRight-GeographicResearch/1.0'}) as r:
 r.raise_for_status()
 with open(target.with_suffix('.part'),'wb') as f:
  for chunk in r.iter_content(1024*1024):f.write(chunk)
 final=r.url
md5=requests.get(url+'.md5',timeout=30);md5.raise_for_status();digest=hashlib.file_digest(open(target.with_suffix('.part'),'rb'),'md5').hexdigest()
if digest!=md5.text.split()[0]:raise RuntimeError('Source checksum mismatch; do not process the partial file')
target.with_suffix('.part').rename(target)
(root/'download.json').write_text(json.dumps({'url':url,'final_url':final,'downloaded_utc':datetime.datetime.now(datetime.timezone.utc).isoformat(),'md5':digest,'license':'ODbL-1.0'},indent=2))
