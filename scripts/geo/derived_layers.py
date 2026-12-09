"""Keep regenerated visual layers separate from retained source fields."""
TERRAIN_FIELDS={'terrainMesh','terrainSurface','terrainWalls','groundSurfaceCuts'}
DERIVED_FIELDS=TERRAIN_FIELDS|{'roadMesh'}
def source_fields(data):return {k:v for k,v in data.items() if k not in DERIVED_FIELDS}
def clear_terrain(data):
 for key in TERRAIN_FIELDS:data.pop(key,None)
 return data
