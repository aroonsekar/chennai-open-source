"""Compare integrated source topology, clipped navigable extent and core history."""
import json,hashlib,time,math
from pathlib import Path
from collections import Counter,defaultdict
from shapely.geometry import shape,box,mapping
from shapely.ops import transform,unary_union
from shapely.strtree import STRtree
from pyproj import Transformer
from road_graph import RoadGraph,add_way,shortest_undirected
from pipeline_scope import settings
R=Path(__file__).resolve().parents[2];V=R/'data/chennai/validation/runtime-road-graph';V.mkdir(parents=True,exist_ok=True);C=settings();P=Transformer.from_crs(4326,32644,always_xy=True).transform;I=Transformer.from_crs(32644,4326,always_xy=True).transform
read=lambda p:json.loads(p.read_text())
def main():
 if (R/'data/chennai/validation/boundary-halo-01-integration.json').exists():raise RuntimeError('Historical south-01 audit: replay d1843f6 in isolation; use audit_boundary_halo_graph.py for the installed boundary extension.')
 start=time.monotonic();features=read(C['source']/'roads.geojson')['features'];old=read(R/'data/chennai/validation/road-components.json');old_members={way:c['component'] for c in old for way in c['way_ids']};scope=C['scope'];full,visible=RoadGraph(),RoadGraph();old_full,old_visible=RoadGraph(),RoadGraph();old_scope=transform(P,box(80.18,12.9,80.32,13.12));by_id={};geo={}
 for f in features:
  g=transform(P,shape(f['geometry']));by_id[f['id']]=f;geo[f['id']]=g;add_way(full,visible,f['id'],f['properties']['nodes'],list(g.coords),scope)
  if f['id'] in old_members:add_way(old_full,old_visible,f['id'],f['properties']['nodes'],list(g.coords),old_scope)
 comps=full.components();clipped=visible.components();main_geoms=[geo[w] for w in comps[0]['ways']];main_tree=STRtree(main_geoms);rows=[];prior_locations=defaultdict(set)
 for index,c in enumerate(comps):
  ways=sorted(c['ways']);old_ids=sorted({old_members[w] for w in ways if w in old_members});new_ids=sorted(set(ways)-set(old_members));gs=[geo[w] for w in ways];g=unary_union(gs);tags=[by_id[w]['properties'] for w in ways]
  for old_id in old_ids:prior_locations[old_id].add(c['id'])
  outside=g.difference(scope).length;boundary=g.intersects(scope.boundary)
  restricted=all(t.get('access') in ['private','no','destination','customers'] for t in tags);service=all(t.get('highway') in ['service','living_street'] for t in tags)
  category='main source component' if index==0 else 'restricted access tags' if restricted else 'crosses exact acquisition boundary' if boundary and outside>.002 else 'service-only island; access review pending' if service else 'unresolved source island'
  nearest=None if index==0 else min(x.distance(main_geoms[int(main_tree.nearest(x))]) for x in gs)
  relation='entirely new source component' if not old_ids else 'merges prior core components' if len(old_ids)>1 else 'extends prior core component' if new_ids else 'retained core component'
  rows.append({'id':c['id'],'rank':index,'nodes':len(c['nodes']),'edges':c['edges'],'way_ids':ways,'way_count':len(ways),'prior_core_components':old_ids,'new_way_ids':new_ids,'relation_to_core':relation,'classification':category,'road_classes':dict(Counter(t.get('highway') for t in tags)),'access_tags':dict(Counter(t.get('access','unspecified') for t in tags)),'motor_vehicle_tags':dict(Counter(t.get('motor_vehicle','unspecified') for t in tags)),'length_inside_scope_m':g.intersection(scope).length,'length_outside_scope_m':outside,'crosses_scope_boundary':boundary and outside>.002,'nearest_main_geometry_m':nearest,'bbox':list(transform(I,g).bounds)})
 assert len(old)==46 and len(comps)==51;assert all(len(v)==1 for v in prior_locations.values()) and len(prior_locations)==46
 full_members={w:c['id'] for c in comps for w in c['ways']};cliprows=[]
 for c in clipped:
  parents={full_members[w] for w in c['ways']};assert len(parents)==1
  cliprows.append({'id':c['id'],'nodes':len(c['nodes']),'edges':c['edges'],'way_ids':sorted(c['ways']),'source_component':next(iter(parents)),'boundary_endpoints':sum(n.startswith('boundary:') for n in c['nodes'])})
 splits=Counter(c['source_component'] for c in cliprows)
 for row in rows:row['visible_components']=splits[row['id']]
 merged_paths=[]
 old_main_nodes={f'n{n}' for way in old[0]['way_ids'] for n in by_id[way]['properties']['nodes']}
 for row in rows:
  if row['relation_to_core']!='merges prior core components':continue
  for old_id in row['prior_core_components']:
   if old_id==0:continue
   start_nodes={f'n{n}' for way in old[old_id]['way_ids'] for n in by_id[way]['properties']['nodes']}
   path=shortest_undirected(full,start_nodes,old_main_nodes);inside=shortest_undirected(visible,start_nodes,old_main_nodes)
   old_inside=start_nodes.intersection(old_visible.parent)
   retained_main=old_main_nodes.intersection(old_visible.parent).intersection(clipped[0]['nodes'])
   actual_visible=shortest_undirected(visible,old_inside,retained_main)
   merged_paths.append({'prior_core_component':old_id,'full_source_path':path,'within_rendered_scope_path':inside,'prior_visible_island_to_current_main_path':actual_visible,'source_path_way_tags':{way:by_id[way]['properties'] for way in set((path or {}).get('edge_way_ids',[]))},'note':'Representative shortest undirected source-node path. Not a permission-aware vehicle route.'})
 (V/'merged-core-paths.json').write_text(json.dumps(merged_paths,indent=2))
 changed=[r for r in rows if r['relation_to_core'] not in ['retained core component'] and r['rank']!=0]
 summary={'source_components':len(comps),'clipped_components':len(clipped),'source_nodes':len(full.parent),'source_edges':len(full.edges),'source_degree_one_nodes':sum(n==1 for n in full.degree().values()),'source_largest_nodes':len(comps[0]['nodes']),'visible_nodes':len(visible.parent),'visible_largest_nodes':len(clipped[0]['nodes']),'visible_edges':len(visible.edges),'prior_core_components':46,'prior_core_visible_components':len(old_visible.components()),'visible_source_edge_length_m':sum(math.dist(visible.coordinates[a],visible.coordinates[b]) for a,b,_ in visible.edges),'component_relationships':dict(Counter(r['relation_to_core'] for r in rows)),'component_classifications':dict(Counter(r['classification'] for r in rows)),'new_minor_components':len(changed),'clipping_splits':[{'source_component':r['id'],'visible_components':r['visible_components'],'rank':r['rank']} for r in rows if r['visible_components']>1],'source_manifest_sha256':hashlib.sha256((C['output']/'manifest.json').read_bytes()).hexdigest(),'source_roads_sha256':hashlib.sha256((C['source']/'roads.geojson').read_bytes()).hexdigest(),'scope_crs':'EPSG:32644','processing_seconds':time.monotonic()-start,'method':'Undirected OSM shared-node connectivity. Full source-way graph is compared with exact-scope clipped source edges. Clipping adds unique boundary endpoints; spatial crossings never create junctions. One-way, barriers and access restrictions are retained evidence, not routing authorization.','limitations':['Source component counts are not a proof of physical drivable connectivity.','Clipped components can be disconnected because their connections lie beyond the acquired/rendered scope.','No geometry is added, moved or deleted by this audit.']}
 (V/'source-components.json').write_text(json.dumps(rows,indent=2));(V/'clipped-components.json').write_text(json.dumps(cliprows,indent=2));(V/'summary.json').write_text(json.dumps(summary,indent=2));(V/'new-components.json').write_text(json.dumps(changed,indent=2));print(json.dumps(summary,indent=2));print('NEW COMPONENTS',json.dumps([{k:r[k] for k in ['id','way_ids','classification','relation_to_core','prior_core_components','bbox','nearest_main_geometry_m']} for r in changed],indent=2))
if __name__=='__main__':main()
