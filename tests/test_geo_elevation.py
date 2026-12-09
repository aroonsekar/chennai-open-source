import sys,unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts/geo'))
from elevation import solve_profiles,nominal_height
class ElevationTests(unittest.TestCase):
 def test_bridge_approaches_share_heights_and_unconnected_crossing_stays_ground(self):
  roads=[([(0,0),(50,0)],{'osm_id':'b','nodes':[1,2],'bridge':'yes','layer':'1'}), ([(50,0),(100,0),(200,0)],{'osm_id':'a','nodes':[2,3,4]}), ([(25,-50),(25,50)],{'osm_id':'cross','nodes':[5,6]})]
  profiles,report=solve_profiles(roads)
  self.assertEqual(profiles['b'],[5,5]);self.assertEqual(profiles['a'],[5,2,0]);self.assertEqual(profiles['cross'],[0,0]);self.assertLessEqual(report['max_edge_slope'],.06)
 def test_missing_layer_bridge_and_tunnel_have_separate_defaults(self):
  self.assertEqual(nominal_height({'bridge':'yes'}),5)
  self.assertEqual(nominal_height({'tunnel':'building_passage'}),0)
  self.assertEqual(nominal_height({'tunnel':'yes','layer':'-2'}),-8)
 def test_layer_transition_is_continuous_at_shared_node(self):
  p,r=solve_profiles([([(0,0),(100,0)],{'osm_id':'a','nodes':[1,2],'bridge':'yes','layer':'1'}), ([(100,0),(200,0)],{'osm_id':'b','nodes':[2,3],'bridge':'yes','layer':'2'})])
  self.assertEqual(p['a'][-1],p['b'][0])
