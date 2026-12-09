import * as T from "three";
import type { Building } from "../types";
// A silhouette study on the verified church footprint. Tower detail/height are
// artistic inferences, not survey measurements. Reference/license in data/chennai/references/photos.
const white = new T.MeshLambertMaterial({ color: "#f3eee0" }),
  tile = new T.MeshLambertMaterial({ color: "#b57456" }),
  dark = new T.MeshLambertMaterial({ color: "#6d5145" });
export function santhomeDetails(b: Building): T.Group | null {
  if (b.id !== "w1115403900") return null;
  const g = new T.Group();
  g.name = "Santhome silhouette study";
  const points = b.rings[0];
  const minX = Math.min(...points.map((p) => p[0]));
  const front = points.filter((p) => p[0] < minX + 10);
  const centerZ = front.reduce((s, p) => s + p[1], 0) / front.length;
  // Offset inside the west/front part of the source polygon; orientation follows its south front edge.
  const x = minX + 7,
    z = centerZ + 2;
  const tower = new T.Mesh(new T.BoxGeometry(5.5, 20, 5.5), white);
  tower.position.set(x, 10, z);
  g.add(tower);
  const spire = new T.Mesh(new T.ConeGeometry(4, 22, 4), white);
  spire.position.set(x, 31, z);
  spire.rotation.y = Math.PI / 4;
  g.add(spire);
  for (const dx of [-2.7, 2.7])
    for (const dz of [-2.7, 2.7]) {
      const pin = new T.Mesh(new T.ConeGeometry(0.7, 6, 6), white);
      pin.position.set(x + dx, 21, z + dz);
      g.add(pin);
    }
  for (const y of [7, 14]) {
    const opening = new T.Mesh(new T.BoxGeometry(0.08, 3.6, 1.5), dark);
    opening.position.set(x - 2.79, y, z);
    g.add(opening);
  }
  const crossA = new T.Mesh(new T.BoxGeometry(0.22, 2, 0.22), white),
    crossB = new T.Mesh(new T.BoxGeometry(0.22, 0.22, 1.2), white);
  crossA.position.set(x, 43, z);
  crossB.position.set(x, 43.3, z);
  g.add(crossA, crossB);
  // Roof colour follows the exact mapped footprint; no inferred rectangular overhang.
  const roofShape = new T.Shape(
    b.rings[0].map(([px, pz]) => new T.Vector2(px, -pz)),
  );
  for (const ring of b.rings.slice(1))
    roofShape.holes.push(
      new T.Path(ring.map(([px, pz]) => new T.Vector2(px, -pz))),
    );
  const roofGeometry = new T.ShapeGeometry(roofShape);
  roofGeometry.rotateX(-Math.PI / 2);
  roofGeometry.translate(0, b.height + 0.32, 0);
  g.add(new T.Mesh(roofGeometry, tile));

  return g;
}
