"""Bounded pinned-source reference paths; never invent a junction or driving right."""
import json,math,hashlib,html
from pathlib import Path
from collections import Counter
from shapely.geometry import shape,box,LineString
from shapely.ops import transform,unary_union
from pyproj import Transformer
from PIL import Image,ImageDraw
from road_graph import RoadGraph,add_way,shortest_undirected,lines
from pipeline_scope import settings
from extract_extension import DRIVE
R=Path(__file__).resolve().parents[2];V=R/'data/chennai/validation/runtime-road-graph';REF=R/'data/chennai/references/runtime-road-graph';O=R/'public/world/road-review/south-01';O.mkdir(parents=True,exist_ok=True);C=settings();P=Transformer.from_crs(4326,32644,always_xy=True).transform;I=Transformer.from_crs(32644,4326,always_xy=True).transform
read=lambda p:json.loads(p.read_text())
def main():
 if (R/'data/chennai/validation/boundary-halo-01-integration.json').exists():raise RuntimeError('Historical south-01 audit: replay d1843f6 in isolation; use audit_boundary_halo_graph.py for the installed boundary extension.')
 source={f['id']:f for f in read(C['source']/'roads.geojson')['features']};components=read(V/'source-components.json');new=read(V/'new-components.json');mainways=set(components[0]['way_ids']);mainnodes={f'n{n}' for w in mainways for n in source[w]['properties']['nodes']};scope=C['scope'];results=[];manifest=read(C['output']/'manifest.json');runtime=[]
 needed=unary_union([box(*read(REF/c['id']/'metadata.json')['map_bounds']) for c in new])
 for sector in manifest['sectors']:
  if not box(*sector['bounds']).intersects(needed):continue
  data=read(C['output']/(sector['id']+'.json'));ox,oy=data['origin']
  for line in data['lines']:
   if line['kind']=='roads':runtime.append((line['id'],LineString([(ox+x,oy-z) for x,z in line['points']])))
 for c in new:
  cid=c['id'];meta=read(REF/cid/'metadata.json');fs=read(REF/cid/'highways.geojson')['features'];tagged=read(REF/cid/'tagged-nodes.json');byid={f['id']:f for f in fs};ways=set(c['way_ids']);full,clipped,drive,drive_clipped=RoadGraph(),RoadGraph(),RoadGraph(),RoadGraph();geos={};same=[]
  for f in fs:
   g=transform(P,shape(f['geometry']));geos[f['id']]=g;add_way(full,clipped,f['id'],f['properties']['nodes'],list(g.coords),scope)
   if f['properties']['highway'] in DRIVE:add_way(drive,drive_clipped,f['id'],f['properties']['nodes'],list(g.coords),scope)
  for w in ways:
   assert w in byid,'Missing component source way in reference window'
   exact=source[w]['properties']['nodes']==byid[w]['properties']['nodes'] and shape(source[w]['geometry']).equals_exact(shape(byid[w]['geometry']),1e-10)
   same.append({'id':w,'nodes_and_coordinates_match':exact});assert exact
  starts={f'n{n}' for w in ways for n in source[w]['properties']['nodes']}
  path=shortest_undirected(full,starts,mainnodes);drivepath=shortest_undirected(drive,starts,mainnodes)
  def clip_path(graph):
   starts={n for a,b,w in graph.edges if w in ways for n in [a,b]};goals={n for a,b,w in graph.edges if w in mainways for n in [a,b]}
   return shortest_undirected(graph,starts,goals)
  visible_path=clip_path(clipped);visible_drive_path=clip_path(drive_clipped)
  def evidence(path):
   if path is None:return None
   ids=list(dict.fromkeys(path['edge_way_ids']));outside=LineString(path['coordinates']).difference(scope).length if len(path['coordinates'])>1 else 0
   return {**path,'outside_rendered_scope_m':outside,'way_tags':{w:byid[w]['properties'] for w in ids},'tagged_path_nodes':[n for n in tagged if 'n'+str(n['id']) in path['nodes']],'missing_from_integrated_drive_layer':[w for w in ids if w not in source]}
  reachable=set(w for part in full.components() if ways.intersection(part['ways']) for w in part['ways'])
  reachable_geometry=unary_union([geos[w] for w in reachable]);reference_window=transform(P,box(*meta['bbox']));outside_reference=reachable_geometry.difference(reference_window).length
  missing=[{'id':f['id'],'inside_scope_m':geos[f['id']].intersection(scope).length} for f in fs if f['properties']['highway'] in DRIVE and f['id'] not in source and geos[f['id']].intersection(scope).length>.002]
  finding=('Pinned drive-class source path exists beyond acquisition; its omission is a geographic boundary effect, not a new junction.' if drivepath else 'Pinned all-highway path uses a category excluded from the current road layer; vehicle access is not certified.' if path else 'No shared-node path to the integrated main network within this bounded pinned reference. Physical continuation remains unresolved.')
  if missing:finding='Reference contains drive-class geometry inside projected scope missing from the accepted source layer; investigate acquisition boundary/category filtering.'
  result={'component':cid,'classification_before_reference':c['classification'],'source_way_count':len(ways),'reference_metadata':meta,'source_identity_checks':same,'reference_highway_classes':dict(Counter(f['properties']['highway'] for f in fs)),'all_highway_path':evidence(path),'drive_class_path':evidence(drivepath),'clipped_all_highway_path':evidence(visible_path),'clipped_drive_class_path':evidence(visible_drive_path),'unexpected_in_scope_drive_ways':missing,'finding':finding,'reachable_reference_way_ids':sorted(reachable),'reachable_bounds_utm':list(reachable_geometry.bounds),'reachable_outside_reference_window_m':outside_reference,'routing_limit':'All searches undirected. One-way, turn restrictions, node barriers and access tags are evidence only, not traversability permissions.'};results.append(result)
  bounds=meta['map_bounds'];x0,y0,x1,y1=bounds;window=box(*bounds);xy=lambda p:((p[0]-x0)/(x1-x0)*768,(y1-p[1])/(y1-y0)*768);folder=O/cid;folder.mkdir(exist_ok=True)
  def stroke(draw,g,color,width):
   for line in lines(g.intersection(window)):
    if len(line.coords)>1:draw.line([xy(p) for p in line.coords],fill=color,width=width)
  for mode in ['reference','runtime']:
   im=Image.new('RGB',(768,768),'#eee7d6');draw=ImageDraw.Draw(im)
   if mode=='reference':
    for f in fs:stroke(draw,geos[f['id']],'#8e9790' if f['properties']['highway'] in DRIVE else '#d49b55',3)
    for w in ways:stroke(draw,geos[w],'#b55655',5)
    if path and len(path['coordinates'])>1:stroke(draw,LineString(path['coordinates']),'#348b87',4)
    for node in tagged:
     if node['tags'].get('barrier'):
      x,y=xy(P(node['lon'],node['lat']));draw.ellipse((x-4,y-4,x+4,y+4),fill='#263e39')
   else:
    for w,g in runtime:stroke(draw,g,'#b55655' if w in ways else '#8e9790',5 if w in ways else 3)
   stroke(draw,scope.boundary,'#ddae54',2);im.save(folder/(mode+'.png'))
  (folder/'reference.json').write_text(json.dumps(meta,indent=2));(folder/'review.json').write_text(json.dumps(result,indent=2));print(cid, finding, 'all path',None if not path else round(path['length_m'],2),'drive path',None if not drivepath else round(drivepath['length_m'],2),'missing',missing,flush=True)
 summary={'components_reviewed':len(results),'source_identity_checks':sum(len(r['source_identity_checks']) for r in results),'drive_class_boundary_paths':sum(r['drive_class_path'] is not None for r in results),'excluded_class_paths':sum(r['all_highway_path'] is not None and r['drive_class_path'] is None for r in results),'unresolved_in_bounded_reference':sum(r['all_highway_path'] is None for r in results),'unexpected_in_scope_drive_ways':sum(len(r['unexpected_in_scope_drive_ways']) for r in results),'source_snapshot':read(REF/'acquisition.json')['source_snapshot'],'method':'Same pinned PBF, six bounded all-highway windows; original nodes/coordinates compared before path search. Matched north-up maps show source all-highway and actual runtime JSON centreline layers. Runtime maps are vector plots, not new WebGL captures. All paths are structural undirected evidence, not traffic/access permission.','components':results}
 (V/'reference-review.json').write_text(json.dumps(summary,indent=2));(O/'reference-review.json').write_text(json.dumps(summary,indent=2));print(json.dumps({k:v for k,v in summary.items() if k!='components'},indent=2))
 # Missing source geometry must remain visible as a failed investigation gate.
 if summary['unexpected_in_scope_drive_ways']:raise RuntimeError('Investigate missing in-scope drive ways before accepting this audit')
if __name__=='__main__':main()
