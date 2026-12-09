import sys,unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts/geo'))
from coastline import sea_from_coastline
from shapely.geometry import box,LineString,Point
from shapely.ops import unary_union

class CoastlineTests(unittest.TestCase):
 def test_narrower_southern_batch_keeps_offshore_water(self):
  # North-up source line: land is west, water east. Southern batch has a
  # narrower eastern edge, so a global-east-face heuristic loses its sea.
  scope=unary_union([box(-300,0,500,500),box(-400,-500,200,0)])
  result=unary_union(sea_from_coastline([LineString([(0,-600),(0,600)])],scope))
  self.assertTrue(result.covers(Point(100,-250)))
  self.assertFalse(result.covers(Point(-100,-250)))
  self.assertLess(result.symmetric_difference(scope.intersection(box(0,-600,600,600))).area,1e-8)
 def test_long_source_segment_is_sampled_inside_envelope(self):
  result=unary_union(sea_from_coastline([LineString([(0,-10000),(0,101)])],box(-100,-100,100,100)))
  self.assertTrue(result.covers(Point(50,0)))
  self.assertAlmostEqual(result.area,20000)
 def test_island_hole_retains_land(self):
  scope=box(-100,-100,100,100)
  # Counterclockwise island boundary has land to its left (inside).
  island=LineString([(-10,-10),(10,-10),(10,10),(-10,10),(-10,-10)])
  result=unary_union(sea_from_coastline([island],scope))
  self.assertFalse(result.covers(Point(0,0)))
  self.assertTrue(result.covers(Point(50,0)))
  self.assertAlmostEqual(result.area,39600)
 def test_incomplete_coastline_fails_instead_of_guessing(self):
  with self.assertRaises(ValueError):sea_from_coastline([LineString([(0,-20),(0,20)])],box(-100,-100,100,100))
if __name__=='__main__':unittest.main()
