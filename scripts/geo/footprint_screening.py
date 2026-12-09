"""Conservative candidate screening, never a physical-footprint certification."""
import math
KNOWN_ML={'Google Open Buildings','Microsoft ML Buildings'}
def provenance(properties):
 sources=[s for s in properties.get('sources',[]) if s.get('property') in ['',None,'geometry']]
 names={s.get('dataset','unknown') for s in sources}
 if 'OpenStreetMap' in names:return 'osm-reuse',None
 if not names or not names.issubset(KNOWN_ML):return 'unknown',None
 confidences=[s.get('confidence') for s in sources if isinstance(s.get('confidence'),(int,float))]
 return 'machine-detected',min(confidences) if len(confidences)==len(sources) else None

def reasons(kind,confidence,valid,area,overlaps,duplicate=False):
 result=[]
 if kind!='machine-detected':result.append(kind)
 if not valid:result.append('invalid-geometry')
 if area<10 or area>100000:result.append('area-outside-screening-range')
 if confidence is None:result.append('confidence-unavailable')
 elif not math.isfinite(confidence) or not 0<=confidence<=1:result.append('invalid-confidence')
 elif confidence<.85:result.append('confidence-below-0.85')
 for name,area_m2 in overlaps.items():
  if area_m2>.5:result.append('overlap-'+name)
 if duplicate:result.append('overlap-other-ml')
 return result
