"""Verify geographic continuity of buffered roads across generated sector edges."""
import json
from pathlib import Path
from collections import defaultdict
from shapely.geometry import Polygon,LineString
from shapely.ops import unary_union
from pipeline_scope import settings
from sector_edges import common_edge
config=settings();root=config['output'];manifest=json.loads((root/'manifest.json').read_text());sectors={};checks=[]
for info in manifest['sectors']:
 d=json.loads((root/(info['id']+'.json')).read_text());ox,oy=d['origin'];polys=[]
 for s in d['surfaces']:
  if s['kind']!='roads':continue
  rings=s['rings'];polys.append(Polygon([(ox+x,oy-z) for x,z in rings[0]], [[(ox+x,oy-z) for x,z in ring] for ring in rings[1:]]))
 geom=unary_union(polys);edges={}
 for key,coords in {'west':[(ox,oy-2000),(ox,oy)],'east':[(ox+2000,oy-2000),(ox+2000,oy)],'north':[(ox,oy),(ox+2000,oy)],'south':[(ox,oy-2000),(ox+2000,oy-2000)]}.items():edges[key]=geom.intersection(LineString(coords))
 sectors[(int(ox),int(oy))]=(info['id'],edges,d)
for (x,y),(id,edges,data) in sectors.items():
 for delta,a,b in [((2000,0),'east','west'),((0,2000),'north','south')]:
  neighbor=sectors.get((x+delta[0],y+delta[1]))
  if not neighbor:continue
  nid,ne,other=neighbor;common=common_edge(data,other,a);left=edges[a].intersection(common);right=ne[b].intersection(common);missing=left.difference(right.buffer(.002)).length+right.difference(left.buffer(.002)).length
  outside=edges[a].difference(common).length+ne[b].difference(common).length
  checks.append({'a':id,'b':nid,'common_coverage_edge_m':common.length,'unpaired_world_edge_road_m':outside,'unmatched_road_surface_m':missing,'pass':missing<.02})
r={'checks':len(checks),'failed':sum(not c['pass'] for c in checks),'max_unmatched_road_surface_m':max(c['unmatched_road_surface_m'] for c in checks),'tolerance_m':.002,'comparisons':checks};(config['validation']/'seams.json').write_text(json.dumps(r,indent=2));print({k:v for k,v in r.items() if k!='comparisons'})

assert r["failed"] == 0, "Road surface seam failures"
