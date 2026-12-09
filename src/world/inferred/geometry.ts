import * as T from "three";
import { mergeGeometries } from "three/addons/utils/BufferGeometryUtils.js";
import type { Ring } from "../types";
export interface InferredBuilding {
  id: string;
  rings: Ring[];
  height: number;
  height_source: string;
  confidence: number;
  sources: Record<string, unknown>[];
}
export interface InferredSector {
  id: string;
  origin: number[];
  buildings: InferredBuilding[];
}
export interface InferredManifest {
  version: number;
  sectors: Record<string, { bytes: number; fragments: number; sha256: string }>;
  unique_candidates: number;
}
// Deliberately distinct from accepted OSM buildings. This is a provenance view.
const material = new T.MeshLambertMaterial({ color: "#689db2" });
export function inferredGeometry(building: InferredBuilding, roofOnly = false) {
  const shape = new T.Shape(
    building.rings[0].map(([x, z]) => new T.Vector2(x, -z)),
  );
  for (const ring of building.rings.slice(1))
    shape.holes.push(new T.Path(ring.map(([x, z]) => new T.Vector2(x, -z))));
  const geometry = roofOnly
    ? new T.ShapeGeometry(shape)
    : new T.ExtrudeGeometry(shape, {
        depth: building.height,
        bevelEnabled: false,
        steps: 1,
        curveSegments: 1,
      });
  geometry.rotateX(-Math.PI / 2);
  geometry.translate(0, roofOnly ? building.height + 0.3 : 0.3, 0);
  return geometry;
}
export function buildInferredSector(data: InferredSector, roofOnly: boolean) {
  const pieces = data.buildings.map((b) => {
    const g = inferredGeometry(b, roofOnly);
    const raw = g.index ? g.toNonIndexed() : g;
    if (raw !== g) g.dispose();
    raw.deleteAttribute("uv");
    return raw;
  });
  if (!pieces.length) return null;
  const merged = mergeGeometries(pieces);
  pieces.forEach((g) => g.dispose());
  if (!merged) throw Error("Unable to batch inferred footprint geometry");
  merged.computeBoundingSphere();
  const mesh = new T.Mesh(merged, material);
  mesh.name = "inferred-footprints";
  mesh.userData.fragments = data.buildings.length;
  // No shadow casting: illustrative six-metre heights are not architectural data.
  return mesh;
}
