import unittest,tempfile,sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts/geo'))
from profile_archive import write_archive,load_archive
from ribbon_profiles import solve,knots
from shapely.geometry import LineString

class PortableProfiles(unittest.TestCase):
    def test_archive_preserves_continuous_profile_and_source_topology(self):
        roads=[]
        for ident,xy,nodes,tags in [('approach',[(0,0),(100,0),(140,20)],[1,2,3],{}),('bridge',[(140,20),(220,20)],[3,4],{'bridge':'yes'})]:
            roads.append({'xy':xy,'width':6,'buffer':LineString(xy).buffer(3,cap_style=1,join_style=1,quad_segs=3),'tags':{'osm_id':ident,'nodes':nodes,**tags}})
        report=solve(roads);cache={'key':'synthetic-fixture','roads':roads,'report':report}
        with tempfile.TemporaryDirectory() as folder:
            file=Path(folder)/'profiles.json.gz';a=write_archive(file,cache,'fixture-source');restored=load_archive(file)
            for before,after in zip(roads,restored['roads']):
                self.assertEqual(before['tags'],after['tags'])
                self.assertEqual(before['heights'],after['heights'])
                self.assertEqual(before['flat_intervals'],after['flat_intervals'])
                self.assertEqual(knots(before),knots(after))
                self.assertTrue(before['buffer'].equals_exact(after['buffer'],0))
            b=write_archive(file,cache,'fixture-source');self.assertEqual(a['sha256'],b['sha256'])
