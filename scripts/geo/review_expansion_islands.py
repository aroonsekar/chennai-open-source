"""Check new islands against the independently preserved complete coastal drive-class extract."""
import sys,json,hashlib
from pathlib import Path
from shapely.geometry import shape,box
from shapely.ops import transform,unary_union
from pyproj import Transformer
from road_graph import RoadGraph,shortest_undirected
R=Path(__file__).resolve().parents[2];identifier=sys.argv[1];assert __import__('re').fullmatch(r'south-\d{2}',identifier)
D=R/'data/chennai/expansion'/identifier/'audit/new-islands';report=json.load(open(D/'report.json'));P=Transformer.from_crs(4326,32644,always_xy=True);I=Transformer.from_crs(32644,4326,always_xy=True)
windows=[box(*row['reference']['bounds_utm']).buffer(2000) for row in report['rows']];window=unary_union(windows);bbox=transform(I.transform,window).bounds
source=R/'data/chennai/master/coastal-roads';index=json.load(open(source/'index.json'));g=RoadGraph();rows=[];features={};checks=[]
for part in index['files']:
 p=source/part['path'];checks.append({'path':part['path'],'sha256':hashlib.sha256(p.read_bytes()).hexdigest()})
 for f in json.load(open(p))['features']:
  line=shape(f['geometry']);a,b,c,d=line.bounds
  if c<bbox[0] or a>bbox[2] or d<bbox[1] or b>bbox[3]:continue
  geo=transform(P.transform,line)
  if not geo.intersects(window):continue
  features[f['id']]=f;xy=list(geo.coords);ns=f['properties']['nodes']
  for a,b,p,q in zip(ns,ns[1:],xy,xy[1:]):g.add(str(a),str(b),f['id'],p,q)
# Accepted-source nodes are reached only by source-exact graph edges.
base=json.load(open(R/'data/chennai/master/roads.geojson'))['features'];accepted_nodes={str(n) for f in base for n in f['properties']['nodes']}
for row in report['rows']:
 path=shortest_undirected(g,row['nodes'],accepted_nodes)
 rows.append({'id':row['id'],'path_to_accepted_source':path,'ways_outside_original_island':None if path is None else sorted(set(path['edge_way_ids'])-set(row['ways'])),'status':'Exact source-class connection exists outside acquisition; boundary truncation, not an invented connector.' if path else 'No path to accepted nodes in this expanded source reference; physical and excluded-class connectivity remain unverified.','path_source_tags':{} if path is None else {sid:features[sid]['properties'] for sid in set(path['edge_way_ids'])}})
out={'source':'Complete preserved coastal drive-class extract, same pinned OSM snapshot','context_crs':'EPSG:32644','context_union_geojson':{'type':'Feature','properties':{'crs':'EPSG:32644'},'geometry':__import__('shapely').geometry.mapping(window)},'source_file_checksums':checks,'regional_reference_ways':len(features),'rows':rows,'limits':'Reference extends each diagnostic map by 2 km. Exact source nodes only; direction/access/physical state and excluded highway classes are not certified. No runtime geometry changed.'}
(D/'expanded-reference-review.json').write_text(json.dumps(out,indent=2));print(json.dumps({'reference_ways':len(features),'rows':[{'id':r['id'],'status':r['status'],'path_length_m':None if r['path_to_accepted_source'] is None else r['path_to_accepted_source']['length_m'],'ways_outside_original_island':r['ways_outside_original_island']} for r in rows]},indent=2))
