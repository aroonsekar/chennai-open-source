"""Source-overlap triage, not permission to move a mapped feature."""
from parameters import number,length
from ribbon_profiles import width

def road_at_grade(tags):
 return not ((tags.get('bridge') not in [None,'no']) or
             (tags.get('tunnel') not in [None,'no','building_passage']) or
             number(tags.get('layer'),0)!=0)

def width_provenance(tags):
 if tags.get('width'):return 'tag'
 return 'lanes-inferred' if tags.get('lanes') else 'class-inferred'

def classify_pair(road,building,centreline_m):
 if road.get('covered')=='yes' or road.get('tunnel')=='building_passage':return 'mapped building passage; verify clearance'
 if building.get('building')=='roof':return 'mapped roof footprint; verify clearance'
 if length(building.get('min_height'),0)>0 or number(building.get('building:min_level'),0)>0:return 'mapped elevated building; verify clearance'
 if centreline_m>.1:return 'centreline intersects footprint'
 return 'tagged-width edge overlap' if width_provenance(road)=='tag' else 'inferred-width edge overlap'
