"""Independent whole-way length and source-node checks for the clipped graph.
Whole-way source intersection is compared with independently clipped graph edges.
No road or runtime geometry is changed.
"""
import json,math
from collections import defaultdict
from shapely.geometry import shape,LineString
from shapely.ops import transform
from pipeline_scope import settings
from road_graph import RoadGraph,add_way,CLIP_GRID_M
from pyproj import Transformer

def main():
 c=settings();project=Transformer.from_crs(4326,32644,always_xy=True);seen={};conflicts=[];full=RoadGraph();clip=RoadGraph();source={};lengths=defaultdict(float)
 for f in json.loads((c['source']/'roads.geojson').read_text())['features']:
  xy=list(transform(project.transform,shape(f['geometry'])).coords);nodes=f['properties']['nodes']
  for node,p in zip(nodes,xy):
   if node in seen and math.dist(p,seen[node]['xy'])>1e-7:conflicts.append({'node':node,'way':f['id'],'prior':seen[node],'xy':p})
   seen[node]={'xy':p,'way':f['id']}
  add_way(full,clip,f['id'],nodes,xy,c['scope']);source[f['id']]=LineString(xy).intersection(c['scope']).length
 for a,b,w in clip.edges:lengths[w]+=math.dist(clip.coordinates[a],clip.coordinates[b])
 rows=[{'id':w,'source_length_m':length,'graph_length_m':lengths[w],'difference_m':length-lengths[w]} for w,length in source.items() if abs(length-lengths[w])>1e-7]
 failed=[r for r in rows if abs(r['difference_m'])>.002]
 report={'source_ways':len(source),'node_coordinate_disagreements':conflicts,'per_way_length_differences_above_0_1um':rows,'failed_above_2mm':failed,'max_way_length_deviation_m':max((abs(r['difference_m']) for r in rows),default=0),'total_source_m':sum(source.values()),'total_graph_m':sum(lengths.values()),'clip_grid_m':CLIP_GRID_M,'method':'Original whole-way intersections versus independently clipped source-edge graph lengths. Micrometre overlay grid only for graph clipping; source node XY is preserved. Same-edge coincident clip endpoints join; different source edges never join by proximity. True scope gaps remain disconnected.'}
 (c['validation']/'graph-clipping-audit.json').write_text(json.dumps(report,indent=2));assert not conflicts and not failed
 print(json.dumps({k:v for k,v in report.items() if k!='per_way_length_differences_above_0_1um'},indent=2))
if __name__=='__main__':main()
