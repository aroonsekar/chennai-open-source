import unittest,json,sys
from pathlib import Path
from shapely import set_precision
from shapely.ops import unary_union
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts/geo'))
from terrain_approaches import geometry
from geometry_metrics import missing_area,floating
class GeometryMetrics(unittest.TestCase):
 def test_equal_actual_ground_polygons_do_not_report_a_sector_size_gap(self):
  fixture=json.loads((Path(__file__).parent/'fixtures/terrain-metric-precision.json').read_text());ground=unary_union([geometry(r) for r in fixture['rings']]);fixed=set_precision(ground,.001)
  self.assertTrue(ground.equals(fixed));self.assertTrue(fixed.equals(floating(fixed)))
  self.assertLess(missing_area(ground,fixed)+missing_area(fixed,ground),1e-8)
if __name__=='__main__':unittest.main()
