import * as T from "three";
import { mergeGeometries } from "three/addons/utils/BufferGeometryUtils.js";
import { project } from "../geo/projection";
import type { Building } from "../types";

/** Source footprint + published 37 m height; tier proportions and ornaments are
 * artistic inferences. See kapaleeshwarar-reference.json for identity evidence.
 * The religious-complex boundary is never used as a building footprint. */
export function kapaleeshwararGeometry(
  b: Building,
  origin: number[],
): T.BufferGeometry | null {
  if (b.id !== "w208567697") return null;
  const ring = b.rings[0].slice(0, -1);
  const cx = ring.reduce((s, p) => s + p[0], 0) / ring.length;
  const cz = ring.reduce((s, p) => s + p[1], 0) / ring.length;
  const pieces: T.BufferGeometry[] = [];
  const paint = (g: T.BufferGeometry, value: string) => {
    const raw = g.index ? g.toNonIndexed() : g;
    if (raw !== g) g.dispose();
    raw.deleteAttribute("uv");
    const c = new T.Color(value),
      colors = new Float32Array(raw.getAttribute("position").count * 3);
    for (let i = 0; i < colors.length; i += 3) {
      colors[i] = c.r;
      colors[i + 1] = c.g;
      colors[i + 2] = c.b;
    }
    raw.setAttribute("color", new T.BufferAttribute(colors, 3));
    pieces.push(raw);
  };
  const prism = (
    scale: number,
    y: number,
    height: number,
    color: string,
    outline = ring,
  ) => {
    const shape = new T.Shape(
      outline.map(
        ([x, z]) =>
          new T.Vector2(cx + (x - cx) * scale, -(cz + (z - cz) * scale)),
      ),
    );
    const g = new T.ExtrudeGeometry(shape, {
      depth: height,
      bevelEnabled: false,
      steps: 1,
      curveSegments: 1,
    });
    g.rotateX(-Math.PI / 2);
    g.translate(0, y + 0.3, 0);
    paint(g, color);
  };
  // The mapped main entrance locates a 3.8 m passage. Opening height and
  // full-depth continuation are inferred; only its horizontal width is tagged.
  const [east, north] = project(80.2702825, 13.0335274);
  const gate = [east - origin[0], origin[1] - north];
  let nearest = Infinity,
    axis = [0, 1];
  ring.forEach((p, i) => {
    const q = ring[(i + 1) % ring.length],
      dx = q[0] - p[0],
      dz = q[1] - p[1],
      length = Math.hypot(dx, dz);
    const t = Math.max(
      0,
      Math.min(
        1,
        ((gate[0] - p[0]) * dx + (gate[1] - p[1]) * dz) / (length * length),
      ),
    );
    const distance = Math.hypot(
      gate[0] - p[0] - t * dx,
      gate[1] - p[1] - t * dz,
    );
    if (distance < nearest) {
      nearest = distance;
      axis = [dx / length, dz / length];
    }
  });
  for (const side of [-1, 1]) {
    const clipped: number[][] = [];
    const signed = (p: number[]) =>
      side * ((p[0] - gate[0]) * axis[0] + (p[1] - gate[1]) * axis[1]) - 1.9;
    ring.forEach((p, i) => {
      const q = ring[(i + 1) % ring.length],
        a = signed(p),
        b = signed(q);
      if (a >= 0) clipped.push(p);
      if (a >= 0 !== b >= 0) {
        const t = a / (a - b);
        clipped.push([p[0] + (q[0] - p[0]) * t, p[1] + (q[1] - p[1]) * t]);
      }
    });
    if (clipped.length >= 3) prism(1, 0, 4, "#b7a483", clipped);
  }
  prism(1, 4, 1.7, "#b7a483");
  const palette = ["#ad7774", "#8faeb0", "#9baf87", "#bda483"];
  // Nine simplified tiers reproduce the taper and colour rhythm, not sculpture.
  for (let tier = 0; tier < 9; tier++) {
    const scale = 0.96 - tier * 0.078,
      y = 5.7 + tier * 3.2;
    prism(scale, y, 0.45, "#a2c0b4");
    prism(scale * 0.94, y + 0.45, 2.45, palette[tier % palette.length]);
    prism(scale * 0.97, y + 2.9, 0.3, "#d6b18a");
    // Small coloured niches, inset from the verified outline; one merged draw.
    ring.forEach((p, i) => {
      const q = ring[(i + 1) % ring.length];
      const count = Math.floor(
        (Math.hypot(q[0] - p[0], q[1] - p[1]) * scale) / 1.8,
      );
      for (let j = 0; j < count; j++) {
        const t = (j + 0.5) / count;
        const x = cx + (p[0] + (q[0] - p[0]) * t - cx) * scale * 0.91;
        const z = cz + (p[1] + (q[1] - p[1]) * t - cz) * scale * 0.91;
        const g = new T.OctahedronGeometry(0.32, 0);
        g.scale(1, 2.4, 1);
        g.translate(x, y + 1.7, z);
        paint(g, palette[(tier + j + 1) % palette.length]);
      }
    });
  }
  prism(0.29, 34.5, 1.3, "#a6b9ac");
  // Source orientation comes from its longest boundary edge.
  let dx = 0,
    dz = 1,
    length = 0;
  ring.forEach((p, i) => {
    const q = ring[(i + 1) % ring.length],
      l = Math.hypot(q[0] - p[0], q[1] - p[1]);
    if (l > length) {
      length = l;
      dx = (q[0] - p[0]) / l;
      dz = (q[1] - p[1]) / l;
    }
  });
  for (let i = -3; i <= 3; i++) {
    const g = new T.ConeGeometry(0.22, 1.2, 6);
    g.translate(cx + dx * i * 0.58, 36.7, cz + dz * i * 0.58);
    paint(g, "#d4af62");
  }
  const result = mergeGeometries(pieces)!;
  pieces.forEach((g) => g.dispose());
  result.computeBoundingSphere();
  return result;
}
