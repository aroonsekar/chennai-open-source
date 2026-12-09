"""Regenerate only sectors affected by imperial width tags; preserve all others."""
import json,subprocess,sys
from pathlib import Path
from shapely.geometry import shape,box
from shapely.ops import transform
from pyproj import Transformer
p=Transformer.from_crs(4326,32644,always_xy=True).transform;roads=json.load(open('data/chennai/master/roads.geojson'))['features'];ss=json.load(open('public/world/manifest.json'))['sectors'];ids=set();affected=[]
for f in roads:
 width=str(f['properties'].get('width',''))
 if not any(u in width.lower() for u in ['ft','feet',"'"]):continue
 affected.append(f['id']);g=transform(p,shape(f['geometry'])).buffer(25)
 for s in ss:
  if g.intersects(box(*s['bounds'])):ids.add(s['id'])
report={'reason':'imperial road width tags previously treated as metres','source_ways':affected,'sectors':sorted(ids)};Path('data/chennai/validation/width-repair.json').write_text(json.dumps(report,indent=2));print(report,flush=True)
subprocess.run([sys.executable,'-W','ignore','scripts/geo/generate.py','--only',*sorted(ids)],check=True)
