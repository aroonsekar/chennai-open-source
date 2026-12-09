import sys,unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts/geo'))
from shapely.geometry import LineString,box
from geometry_metrics import window_containment

class WindowMetrics(unittest.TestCase):
 def test_shallow_crossing_preserves_tolerance_before_window_cut(self):
  window=box(-1,0,10,10);source=LineString([(-1,-.01),(11,.11)]);actual=LineString([(-1,-.0095),(11,.1105)])
  self.assertGreater(source.intersection(window).hausdorff_distance(actual.intersection(window)),.02)
  self.assertEqual(window_containment(source,actual,window,True),{'missing_beyond_2mm':0.,'outside_beyond_2mm':0.})
 def test_true_line_displacement_still_fails(self):
  result=window_containment(LineString([(-1,1),(11,1)]),LineString([(-1,1.01),(11,1.01)]),box(0,0,10,10),True)
  self.assertGreater(result['missing_beyond_2mm'],9.9);self.assertGreater(result['outside_beyond_2mm'],9.9)
 def test_missing_building_area_still_fails(self):
  result=window_containment(box(0,0,10,10),box(0,0,5,10),box(-1,-1,11,11))
  self.assertGreater(result['missing_beyond_2mm'],49.)
