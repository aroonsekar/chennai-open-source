import unittest,sys
from pathlib import Path
from shapely.geometry import LineString
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts/geo'))
from vertical_seams import road_edges,compare
class VerticalSeams(unittest.TestCase):
 def test_adjacent_local_frames_reconstruct_the_same_rising_world_edge(self):
  left={'origin':[400000,1440000],'roadMesh':[{'positions':[2000,2,20,2000,5,70,1990,2,20]}]}
  right={'origin':[402000,1440000],'roadMesh':[{'positions':[0,2,20,10,2,20,0,5,70],'indices':[0,1,2]}]}
  a=road_edges(left)['east'];b=road_edges(right)['west'];self.assertTrue(compare(a,b)['passes'])
  self.assertAlmostEqual(a.bounds[0],1439930);self.assertAlmostEqual(a.bounds[3],5)
 def test_height_step_and_missing_neighbour_fail(self):
  from shapely.geometry import GeometryCollection
  a=LineString([(0,0),(20,2)]);b=LineString([(0,.5),(20,2.5)])
  self.assertFalse(compare(a,b)['passes']);self.assertFalse(compare(a,GeometryCollection())['passes'])
if __name__=='__main__':unittest.main()
