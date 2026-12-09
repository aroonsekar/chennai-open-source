import sys,unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"scripts/geo"))
from shapely.geometry import Polygon,box
from building_geometry import replace_with_parts
class BuildingOverlay(unittest.TestCase):
 def test_quantized_parts_do_not_leave_zero_width_towers(self):
  outline=box(1000,1000,1010,1010)
  part=box(1000.00004,1000.00004,1010.00004,1010.00004)
  self.assertTrue(replace_with_parts(outline,[part]).is_empty)
 def test_real_uncovered_wing_is_preserved(self):
  result=replace_with_parts(box(0,0,20,10),[box(0,0,10,10)])
  self.assertAlmostEqual(result.area,100)
  self.assertEqual(result.bounds,(10,0,20,10))
