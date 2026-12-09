"""Use one precision model for measurements; never change source coordinates."""
from shapely import set_precision

def floating(g):
 # A zero grid resets precision metadata without moving existing coordinates.
 # Mixing a fixed-precision polygon with a floating buffer can produce a GEOS
 # overlay complement even when the original polygons compare equal.
 return set_precision(g,0)

def missing_area(a,b,tolerance=.002):
 a,b=floating(a),floating(b)
 return a.difference(b.buffer(tolerance)).area


def window_containment(source, actual, window, linear=False, tolerance=.002):
 """Apply tolerance before truncation at an arbitrary inspection edge.

 A sub-millimetre offset at a shallow crossing can move the clipped endpoint
 centimetres along the window edge. Compare each in-window geometry against
 the opposite untrimmed geometry; retain raw clipped metrics separately.
 """
 a=floating(source).intersection(window).difference(floating(actual).buffer(tolerance))
 b=floating(actual).intersection(window).difference(floating(source).buffer(tolerance))
 return {'missing_beyond_2mm':a.length if linear else a.area,
         'outside_beyond_2mm':b.length if linear else b.area}
