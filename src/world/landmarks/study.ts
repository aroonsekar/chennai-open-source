import * as T from "three";
import { mergeGeometries } from "three/addons/utils/BufferGeometryUtils.js";
import type { LandmarkStudy } from "../types";

/** Render explicitly inferred architectural layers, without altering source XY. */
export function studyGeometry(study: LandmarkStudy): T.BufferGeometry {
  const pieces = study.parts.map((part) => {
    const shape = new T.Shape(
      part.rings[0].map(([x, z]) => new T.Vector2(x, -z)),
    );
    for (const ring of part.rings.slice(1))
      shape.holes.push(new T.Path(ring.map(([x, z]) => new T.Vector2(x, -z))));
    let g: T.BufferGeometry = part.roof
      ? new T.ShapeGeometry(shape)
      : new T.ExtrudeGeometry(shape, {
          depth: part.top - part.bottom,
          bevelEnabled: false,
          steps: 1,
          curveSegments: 1,
        });
    if (part.triangles) {
      g.dispose();
      g = new T.BufferGeometry();
      g.setAttribute(
        "position",
        new T.Float32BufferAttribute(
          part.triangles.flatMap(([x, z, y]) => [x, y + 0.3, z]),
          3,
        ),
      );
      if (part.indices) {
        g.setIndex(part.indices);
        const indexed = g;
        g = indexed.toNonIndexed();
        indexed.dispose();
      }
      g.computeVertexNormals();
    } else {
      g.rotateX(-Math.PI / 2);
      g.translate(0, part.bottom + 0.3, 0);
    }
    if (part.roof && !part.triangles) {
      const p = g.getAttribute("position"),
        r = part.roof;
      for (let i = 0; i < p.count; i++) {
        const angle = Math.atan2(
          p.getZ(i) - r.center[1],
          p.getX(i) - r.center[0],
        );
        const difference = Math.atan2(
          Math.sin(angle - r.angle),
          Math.cos(angle - r.angle),
        );
        const peak = Math.max(0, 1 - Math.abs(difference) / r.halfAngle);
        p.setY(i, part.top + 0.3 + peak * r.rise);
      }
      g.computeVertexNormals();
    }
    if (g.index) {
      const indexed = g;
      g = g.toNonIndexed();
      indexed.dispose();
    }
    g.deleteAttribute("uv");
    const c = new T.Color(part.color),
      colors = new Float32Array(g.getAttribute("position").count * 3);
    for (let i = 0; i < colors.length; i += 3) {
      colors[i] = c.r;
      colors[i + 1] = c.g;
      colors[i + 2] = c.b;
    }
    g.setAttribute("color", new T.BufferAttribute(colors, 3));
    return g;
  });
  const merged = mergeGeometries(pieces)!;
  pieces.forEach((g) => g.dispose());
  merged.computeBoundingSphere();
  return merged;
}
