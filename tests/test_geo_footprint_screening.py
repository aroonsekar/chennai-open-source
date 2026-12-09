import sys,unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts/geo'))
from footprint_screening import provenance,reasons
class FootprintScreening(unittest.TestCase):
 def test_osm_reuse_is_never_independent_ml_evidence(self):
  props={'sources':[{'dataset':'OpenStreetMap','property':''},{'dataset':'Google Open Buildings','property':'','confidence':.99}]}
  self.assertEqual(provenance(props),('osm-reuse',None))
 def test_height_metadata_does_not_establish_geometry_lineage(self):
  self.assertEqual(provenance({'sources':[{'dataset':'Google Open Buildings','property':'height','confidence':.99}]}),('unknown',None))
 def test_missing_confidence_and_overlap_never_pass_silently(self):
  self.assertIn('confidence-unavailable',reasons('machine-detected',None,True,30,{}))
  self.assertIn('overlap-water',reasons('machine-detected',.9,True,30,{'water':.6}))
  self.assertIn('overlap-other-ml',reasons('machine-detected',.9,True,30,{},True))
 def test_nonfinite_or_out_of_range_confidence_cannot_pass(self):
  for c in [float('nan'),float('inf'),1.1,-.1]:self.assertIn('invalid-confidence',reasons('machine-detected',c,True,30,{}))
 def test_screen_uses_conservative_confidence_and_retains_all_reasons(self):
  kind,c=provenance({'sources':[{'dataset':'Google Open Buildings','confidence':.91},{'dataset':'Microsoft ML Buildings','confidence':.8}]})
  self.assertEqual(c,.8)
  self.assertEqual(set(reasons(kind,c,False,5,{'roads':5,'parks':10})),{'confidence-below-0.85','invalid-geometry','area-outside-screening-range','overlap-roads','overlap-parks'})
