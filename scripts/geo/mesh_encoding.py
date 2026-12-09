"""Lossless triangle indexing; does not simplify or quantize coordinates."""
import hashlib,struct

def triangles(mesh):
 p=mesh['positions'];indices=mesh.get('indices',range(len(p)//3))
 for i in range(0,len(indices),3):yield [p[indices[i+j]*3:indices[i+j]*3+3] for j in range(3)]

def digest(mesh):
 h=hashlib.sha256()
 for triangle in triangles(mesh):
  for vertex in triangle:h.update(struct.pack('<3d',*(v if v else 0.0 for v in vertex)))
 return h.hexdigest()

def pack(mesh):
 vertices=[];indices=[];lookup={}
 for triangle in triangles(mesh):
  for vertex in triangle:
   key=tuple(vertex)
   if key not in lookup:lookup[key]=len(vertices)//3;vertices.extend(vertex)
   indices.append(lookup[key])
 result={**mesh,'positions':vertices,'indices':indices}
 if digest(mesh)!=digest(result):raise RuntimeError('Indexed encoding changed ordered triangle coordinates')
 return result
