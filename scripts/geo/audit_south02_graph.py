"""Measure exact-scope graph changes and verify the five retained reference connectors across the next southern band.
Undirected source topology is not a traffic/access permission certificate.
"""
import json,math,time,hashlib
from shapely.geometry import shape,LineString
from shapely.ops import transform
from pipeline_scope import ROOT,PROJECT,settings
from road_graph import RoadGraph,add_way

def main(identifier=None):
 start=time.monotonic();config=settings();identifier=config['id'] if config['candidate'] else identifier or 'south-02';assert __import__('re').fullmatch(r'south-[0-9]{2}',identifier);assert config['candidate'] or (ROOT/'data/chennai/validation'/f'{identifier}-integration.json').exists()
 features=json.loads((config['source']/'roads.geojson').read_text())['features'];byid={f['id']:f for f in features};full=RoadGraph();clipped=RoadGraph()
 for f in features:add_way(full,clipped,f['id'],f['properties']['nodes'],list(transform(PROJECT.transform,shape(f['geometry'])).coords),config['scope'])
 def summary(graph):
  groups=graph.components()
  return {'nodes':len(graph.parent),'edges':len(graph.edges),'components':len(groups),'largest_component_nodes':len(groups[0]['nodes']),'edge_length_m':sum(math.dist(graph.coordinates[a],graph.coordinates[b]) for a,b,_ in graph.edges)}
 old=json.loads((ROOT/'data/chennai/validation/runtime-road-graph/reference-review.json').read_text());edges={(way,min(a,b),max(a,b)) for a,b,way in clipped.edges};rows=[]
 for component in old['components']:
  path=component['drive_class_path']
  if path is None:continue
  missing=[(way,a,b) for way,a,b in zip(path['edge_way_ids'],path['nodes'],path['nodes'][1:]) if (way,min(a,b),max(a,b)) not in edges]
  outside=LineString(path['coordinates']).difference(config['scope'].buffer(.001)).length
  tags={sid:byid[sid]['properties'] for sid in sorted(set(path['edge_way_ids']))}
  row={'component':component['component'],'reference_length_m':path['length_m'],'reference_edges':len(path['edge_way_ids']),'missing_exact_source_edges':missing,'outside_proposed_scope_beyond_1mm_m':outside,'access_tags':{sid:{k:v for k,v in p.items() if k in ['access','vehicle','motor_vehicle','motorcar','oneway','surface','highway']} for sid,p in tags.items()}}
  rows.append(row);assert not missing and outside<.001,row
 report={'status':'isolated candidate source graph; no public promotion' if config['candidate'] else 'installed source graph; topology only, not traffic/access certification','source_roads_sha256':hashlib.sha256((config['source']/'roads.geojson').read_bytes()).hexdigest(),'scope_area_km2':config['scope'].area/1e6,'full_source':summary(full),'clipped_proposed_scope':summary(clipped),'reference_connectors':rows,'processing_seconds':time.monotonic()-start,'limits':'Shared OSM nodes only; geometric crossings do not create junctions. Includes private roads and does not apply one-way/turn restrictions. Track-only sixth connector remains excluded by source-class policy. Component totals can increase with newly acquired islands even when previous components reconnect.'}
 out=(ROOT/'data/chennai/expansion'/config['id']/'audit/road-graph.json' if config['candidate'] else ROOT/'data/chennai/validation'/f'{identifier}-road-graph.json');out.write_text(json.dumps(report,indent=2));print(json.dumps(report,indent=2))
if __name__=='__main__':
 import argparse
 parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('identifier',nargs='?');main(parser.parse_args().identifier)
