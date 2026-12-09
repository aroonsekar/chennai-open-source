import sys,unittest
from pathlib import Path
from shapely.geometry import box,LineString,GeometryCollection
from shapely.ops import unary_union
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts/geo'))
from sector_edges import cell_coverage,common_edge,height_mask
from vertical_seams import compare

def cell(ox,maximum_y=2000):
 return {'origin':[ox,2000],'coverage':[[[[0,2000],[2000,2000],[2000,2000-maximum_y],[0,2000-maximum_y],[0,2000]]]]}

class GeographicSectorEdges(unittest.TestCase):
 def test_line_only_neighbour_contact_does_not_add_acquired_area(self):
  scope=unary_union([box(0,2000,2000,4000),box(1000,0,2000,2000)])
  raw=scope.intersection(box(0,0,2000,2000))
  self.assertEqual(raw.geom_type,'GeometryCollection')
  self.assertTrue(cell_coverage(scope,[0,0,2000,2000]).equals(box(1000,0,2000,2000)))
 def test_outer_coverage_edge_is_reportable_but_not_a_shared_seam(self):
  edge=common_edge(cell(0),cell(2000,1000),'east');self.assertEqual(edge.length,1000)
  mask=height_mask(edge,'east');a=unary_union([LineString([(100,0),(110,0)]),LineString([(1500,0),(1510,0)])]);b=LineString([(100,0),(110,0)])
  self.assertEqual(a.difference(mask).length,10)
  self.assertTrue(compare(a.intersection(mask),b.intersection(mask))['passes'])
 def test_missing_surface_inside_shared_coverage_still_fails(self):
  mask=height_mask(common_edge(cell(0),cell(2000,1000),'east'),'east')
  road=LineString([(100,0),(110,0)]).intersection(mask)
  self.assertFalse(compare(road,GeometryCollection())['passes'])
 def test_height_discontinuity_inside_shared_coverage_still_fails(self):
  mask=height_mask(common_edge(cell(0),cell(2000,1000),'east'),'east')
  self.assertFalse(compare(LineString([(100,0),(110,0)]).intersection(mask),LineString([(100,1),(110,1)]).intersection(mask))['passes'])
if __name__=='__main__':unittest.main()
