"""Optional Overture reference query; never merges ML footprints into the verified OSM layer."""
import os,json
from pathlib import Path
from datetime import datetime,timezone
from pyarrow import fs
import overturemaps.core as core
from overturemaps.cli import cli
proxy=os.environ.get('HTTPS_PROXY') or os.environ.get('https_proxy')
def filesystem(connect_timeout=None,request_timeout=None):
    options={'anonymous':True,'region':'us-west-2','connect_timeout':15,'request_timeout':45}
    if proxy:options['proxy_options']=proxy
    return fs.S3FileSystem(**options)
core._s3_filesystem=filesystem
cli(['download','--bbox=80.274,13.0815,80.278,13.084','-f','geojson','--type=building','--release=2026-10-21.0','-o','data/chennai/references/metadata/central-overture.geojson'],standalone_mode=False)
Path('data/chennai/references/metadata/central-overture-reference.json').write_text(json.dumps({'source':'Overture Maps Foundation, buildings theme','release':'2026-10-21.0','acquired':datetime.now(timezone.utc).isoformat(),'bbox':[80.274,13.0815,80.278,13.084],'crs':'EPSG:4326','format':'vector GeoJSON; no raster zoom','attribution':'© OpenStreetMap contributors, Overture Maps Foundation; Microsoft Global ML Building Footprints; Google Open Buildings','license':'Overture buildings theme ODbL-1.0; Google source CC BY 4.0; per-feature lineage retained','documentation':'https://docs.overturemaps.org/attribution/','use':'Reference only; ML-derived additions are not verified footprints and are not added to the rendered world.'},indent=2))
