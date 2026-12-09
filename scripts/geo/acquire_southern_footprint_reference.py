"""Pinned, licensed Overture reference; never modifies accepted OSM/runtime data."""
import os,json,hashlib,time
from pathlib import Path
from datetime import datetime,timezone
from pyarrow import fs
import overturemaps.core as core
from overturemaps.cli import cli
ROOT=Path(__file__).resolve().parents[2]
OUT=ROOT/'data/chennai/references/south-01-buildings';OUT.mkdir(parents=True,exist_ok=True)
BBOX=[80.18,12.84,80.32,12.90];RELEASE='2026-10-21.0'
proxy=os.environ.get('HTTPS_PROXY') or os.environ.get('https_proxy')
def filesystem(connect_timeout=None,request_timeout=None):
 options={'anonymous':True,'region':'us-west-2','connect_timeout':15,'request_timeout':45}
 if proxy:options['proxy_options']=proxy
 return fs.S3FileSystem(**options)
core._s3_filesystem=filesystem
start=time.monotonic();target=OUT/'overture.geojson'
cli(['download','--bbox='+','.join(map(str,BBOX)),'-f','geojson','--type=building','--release='+RELEASE,'-o',str(target)],standalone_mode=False)
features=json.loads(target.read_text())['features']
record={'source':'Overture Maps Foundation buildings theme','release':RELEASE,'acquired':datetime.now(timezone.utc).isoformat(),'bbox':BBOX,'crs':'EPSG:4326','format':'vector GeoJSON; no raster zoom','features':len(features),'bytes':target.stat().st_size,'sha256':hashlib.sha256(target.read_bytes()).hexdigest(),'processing_seconds':time.monotonic()-start,'attribution':'© OpenStreetMap contributors; Overture Maps Foundation; Microsoft Global ML Building Footprints; Google Open Buildings','license':'Overture buildings theme ODbL-1.0; Google Open Buildings source CC BY 4.0. Per-feature sources retained; missing license fields do not remove attribution obligations.','documentation':'https://docs.overturemaps.org/attribution/','status':'Reference only; reused OSM is not independent evidence, ML footprints are inferred candidates. No runtime or master OSM changes.'}
(OUT/'acquisition.json').write_text(json.dumps(record,indent=2));print(json.dumps(record,indent=2))
