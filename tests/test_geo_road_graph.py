import unittest,sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts/geo'))
from road_graph import RoadGraph,add_way,shortest_undirected
from shapely.geometry import box
class SourceGraph(unittest.TestCase):
 def test_crossing_coordinates_do_not_create_osm_junctions(self):
  a,b=RoadGraph(),RoadGraph();scope=box(0,0,10,10)
  add_way(a,b,'one',[1,2],[(1,5),(9,5)],scope);add_way(a,b,'two',[3,4],[(5,1),(5,9)],scope)
  self.assertEqual(len(b.components()),2)
 def test_external_shared_node_does_not_connect_clipped_roads(self):
  a,b=RoadGraph(),RoadGraph();scope=box(0,0,10,10)
  add_way(a,b,'one',[1,2],[(1,3),(20,5)],scope);add_way(a,b,'two',[3,2],[(1,7),(20,5)],scope)
  self.assertEqual(len(a.components()),1);self.assertEqual(len(b.components()),2)
 def test_same_way_reentry_keeps_disconnected_visible_segments(self):
  a,b=RoadGraph(),RoadGraph();scope=box(0,0,10,10)
  add_way(a,b,'one',[1,2,3,4],[(2,3),(20,3),(20,7),(2,7)],scope)
  self.assertEqual(len(a.components()),1);self.assertEqual(len(b.components()),2)
 def test_real_shared_boundary_node_is_retained(self):
  a,b=RoadGraph(),RoadGraph();scope=box(0,0,10,10)
  add_way(a,b,'one',[1,2],[(2,3),(10,5)],scope);add_way(a,b,'two',[2,3],[(10,5),(2,7)],scope)
  self.assertEqual(len(b.components()),1);self.assertIn('n2',b.coordinates)

 def test_explicit_zero_length_osm_edge_preserves_identity_connection(self):
  a,b=RoadGraph(),RoadGraph();scope=box(0,0,10,10)
  add_way(a,b,'one',[1,2],[(1,5),(5,5)],scope);add_way(a,b,'zero',[2,3],[(5,5),(5,5)],scope);add_way(a,b,'two',[3,4],[(5,5),(9,5)],scope)
  self.assertEqual(len(b.components()),1)
  path=shortest_undirected(b,{'n1'},{'n4'});self.assertEqual(path['length_m'],8);self.assertEqual(path['edge_way_ids'],['one','zero','two'])

 def test_projected_acquisition_seam_cannot_drop_or_disconnect_a_source_loop(self):
  import json,math
  from shapely.geometry import shape
  f=json.loads((Path(__file__).parent/'fixtures/graph-w1255218511.json').read_text())
  a,b=RoadGraph(),RoadGraph();xy=f['projected_coordinates'];nodes=f['source']['properties']['nodes']
  add_way(a,b,f['source']['id'],nodes,xy,shape(f['scope']))
  expected=sum(math.dist(p,q) for p,q in zip(xy,xy[1:]))
  actual=sum(math.dist(b.coordinates[p],b.coordinates[q]) for p,q,w in b.edges)
  self.assertAlmostEqual(actual,expected,places=6)
  self.assertEqual(len(b.components()),1)
  for n,p in zip(nodes,xy):self.assertEqual(tuple(b.coordinates[f'n{n}']),tuple(p))

 def test_real_scope_gap_remains_disconnected(self):
  a,b=RoadGraph(),RoadGraph();scope=box(0,0,4,10).union(box(4.001,0,10,10))
  add_way(a,b,'one',[1,2],[(1,5),(9,5)],scope)
  self.assertEqual(len(b.components()),2)
