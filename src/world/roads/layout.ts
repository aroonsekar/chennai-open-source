import type { SectorData, Ring } from "../types";
import { inPolygon } from "../../driving/surface";
import { RoadPath, RoadSurface, hash } from "./surface";
import type { RoadLayout, XY } from "./types";
const asRings = (r: Ring[]) => r as XY[][];
/** Pure deterministic near-road layout. Every paint vertex is checked against rendered road support. */
export function roadLayout(
  data: SectorData,
  center: number[],
  radius: number,
): RoadLayout {
  const out: RoadLayout = {
    paint: [],
    wear: [],
    wearColors: [],
    signals: [],
    medians: [],
    collider: { floors: [], poles: [] },
    stats: {
      roads: 0,
      edgeSegments: 0,
      laneSegments: 0,
      crossings: 0,
      sourcedCrossings: 0,
      inferredCrossings: 0,
      signals: 0,
      potholes: 0,
      patches: 0,
      medians: 0,
      rejectedSupport: 0,
      rejectedGrade: 0,
      rejectedPoleOnRoad: 0,
    },
  };
  if (!data.roadCatalogue) return out;
  const surface = new RoadSurface(data),
    rows = data.roadCatalogue.roads.map((r) => ({
      r,
      l: data.lines[r.line],
      path: new RoadPath(data.lines[r.line].points),
    }));
  const close = (x: number, z: number, margin = 0) =>
    Math.hypot(x - center[0], z - center[1]) < radius + margin;
  const ownership = (x: number, z: number) =>
    x >= 0 && z >= 0 && x < 2000 && z < 2000;
  const clearLand = (x: number, z: number) =>
    !(
      data.surfaces.some(
        (s) => s.kind === "water" && inPolygon(x, z, asRings(s.rings)),
      ) ||
      data.buildings.some(
        (b) => (b.min_height ?? 0) < 2 && inPolygon(x, z, asRings(b.rings)),
      )
    );
  const nearJunction = (
    r: (typeof rows)[number]["r"],
    x: number,
    z: number,
    extra = 0,
  ) => r.junctions.some((p) => Math.hypot(p[0] - x, p[1] - z) < p[2] + extra);
  function polygon(
    points: XY[],
    target: number[],
    height: number,
    color?: number[],
    lift = 0.018,
  ) {
    // Clip at sector bounds so adjacent tiles meet rather than dropping a whole boundary quad.
    for (const [axis, bound, sign] of [
      [0, 0, 1],
      [0, 2000, -1],
      [1, 0, 1],
      [1, 2000, -1],
    ]) {
      const clipped: XY[] = [];
      for (let i = 0; i < points.length; i++) {
        const a = points[i],
          b = points[(i + 1) % points.length],
          insideA = (a[axis] - bound) * sign >= -1e-7,
          insideB = (b[axis] - bound) * sign >= -1e-7;
        if (insideA) clipped.push(a);
        if (insideA !== insideB) {
          const t = (bound - a[axis]) / (b[axis] - a[axis]);
          clipped.push([a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t]);
        }
      }
      points = clipped;
    }
    if (points.length < 3) return false;
    const ys = points.map((p) => surface.height(...p, height));
    if (ys.some((y) => y === null)) {
      out.stats.rejectedSupport++;
      return false;
    }
    if (ys.some((y) => Math.abs(y! - height) > 0.7)) {
      out.stats.rejectedGrade++;
      return false;
    }
    // All emitted triangles get a centre and edge-midpoint support check too: corners alone can span a hole.
    const tri: number[] = [];
    for (let i = 1; i < points.length - 1; i++) {
      const ids = [0, i, i + 1];
      const probes: XY[] = [
        [
          ids.reduce((s, j) => s + points[j][0], 0) / 3,
          ids.reduce((s, j) => s + points[j][1], 0) / 3,
        ],
      ];
      for (let j = 0; j < 3; j++)
        probes.push([
          (points[ids[j]][0] + points[ids[(j + 1) % 3]][0]) / 2,
          (points[ids[j]][1] + points[ids[(j + 1) % 3]][1]) / 2,
        ]);
      if (probes.some((p) => surface.height(...p, height) === null)) {
        out.stats.rejectedSupport++;
        return false;
      }
      for (const j of ids) tri.push(points[j][0], ys[j]! + lift, points[j][1]);
    }
    target.push(...tri);
    if (color)
      for (let i = 0; i < tri.length; i += 3) out.wearColors.push(...color);
    return true;
  }
  function stripe(
    path: RoadPath,
    a: number,
    b: number,
    offset: number,
    width: number,
    height: number,
  ) {
    const p = path.at(a),
      q = path.at(b);
    return polygon(
      [
        [p.x - p.tz * (offset - width / 2), p.z + p.tx * (offset - width / 2)],
        [q.x - q.tz * (offset - width / 2), q.z + q.tx * (offset - width / 2)],
        [q.x - q.tz * (offset + width / 2), q.z + q.tx * (offset + width / 2)],
        [p.x - p.tz * (offset + width / 2), p.z + p.tx * (offset + width / 2)],
      ],
      out.paint,
      height,
    );
  }
  const usedFeatures = new Set<string>(),
    crossingPositions: XY[] = [];
  for (const { r, l, path } of rows) {
    if (
      path.points.length < 2 ||
      path.closest(center[0], center[1]).distance > radius + r.width
    )
      continue;
    out.stats.roads++;
    const highway = l.tags.highway,
      major = ["primary", "secondary", "tertiary", "trunk"].some(
        (k) => highway === k,
      ),
      oneway = l.tags.oneway === "yes" || l.tags.oneway === "-1",
      unmarked =
        r.markings === "no" ||
        ["unpaved", "gravel", "dirt", "ground", "sand"].includes(
          l.tags.surface,
        ) ||
        ["service", "living_street"].includes(highway);
    const nominal =
      l.tags.tunnel === "yes" ? -4 : l.tags.bridge === "yes" ? 5 : 0.12;
    const lanes = Math.max(
      1,
      Math.min(
        6,
        Number.parseInt(l.tags.lanes) || (oneway ? (r.width >= 7 ? 2 : 1) : 2),
      ),
    );
    for (let a = -(r.phase % 2); a < path.length - 0.1; a += 2) {
      const b = Math.min(path.length, a + 2),
        p = path.at((a + b) / 2);
      if (!close(p.x, p.z) || nearJunction(r, p.x, p.z)) continue;
      const y = surface.height(p.x, p.z, nominal);
      if (y === null) continue;
      if (!unmarked && r.width >= 5)
        for (const side of [-1, 1])
          if (stripe(path, a, b, side * (r.width / 2 - 0.38), 0.11, y))
            out.stats.edgeSegments++;
    }
    if (!unmarked && r.width >= 6.3 && (major || l.tags.lanes)) {
      for (
        let start = Math.floor((r.phase - 4) / 9) * 9 - r.phase;
        start < path.length;
        start += 9
      ) {
        const end = Math.min(path.length, start + 4);
        for (let a = Math.max(0, start); a < end - 0.05; a += 2) {
          const b = Math.min(end, a + 2),
            p = path.at((a + b) / 2);
          if (
            !close(p.x, p.z) ||
            nearJunction(r, p.x, p.z) ||
            r.features.some((f) => Math.abs((a + b) / 2 - f.station) < 7)
          )
            continue;
          if (
            major &&
            r.junctions.some((j) => {
              const q = path.closest(j[0], j[1]);
              return (
                Math.abs((a + b) / 2 - q.station - j[2] - 4) < 5 &&
                hash(l.id + ":" + Math.round(q.station)) < 0.22
              );
            })
          )
            continue;
          const y = surface.height(p.x, p.z, nominal);
          if (y === null) continue;
          for (let lane = 1; lane < lanes; lane++)
            if (
              stripe(
                path,
                a,
                b,
                -r.width / 2 + (lane * r.width) / lanes,
                0.14,
                y,
              )
            )
              out.stats.laneSegments++;
        }
      }
    }
    const crossing = (s: number, sourced: boolean) => {
      const p = path.at(s);
      if (
        !close(p.x, p.z) ||
        !ownership(p.x, p.z) ||
        crossingPositions.some((q) => Math.hypot(q[0] - p.x, q[1] - p.z) < 9)
      )
        return;
      const h = surface.height(p.x, p.z, nominal);
      if (h === null || Math.abs(h - 0.12) > 0.5) return;
      let n = 0;
      for (let x = -r.width / 2 + 0.6; x < r.width / 2 - 0.3; x += 0.82)
        if (stripe(path, s - 1.25, s + 1.25, x, 0.43, h)) n++;
      if (n >= 3) {
        out.stats.crossings++;
        out.stats[sourced ? "sourcedCrossings" : "inferredCrossings"]++;
        crossingPositions.push([p.x, p.z]);
        stripe(path, s - 3.3, s - 3.05, 0, r.width - 0.9, h);
      }
    };
    for (const f of r.features) {
      if (!close(...f.xy) || usedFeatures.has(f.id)) continue;
      // Prefer the nearest represented road rather than decorating every road in a node's search buffer.
      const nearest = rows.reduce(
        (best, row) => {
          const hit = row.path.closest(...f.xy);
          return hit.distance < best.distance
            ? { distance: hit.distance, line: row.r.line }
            : best;
        },
        { distance: Infinity, line: -1 },
      );
      if (nearest.line !== r.line) continue;
      if (f.kind === "crossing") {
        if (f.tags.crossing !== "unmarked" && f.tags.crossing !== "no")
          crossing(f.station, true);
        usedFeatures.add(f.id);
      }
      if (f.kind === "traffic_signals") {
        const s = Math.max(3, Math.min(path.length - 3, f.station)),
          p = path.at(s);
        if (!ownership(p.x, p.z)) continue;
        const y = surface.height(p.x, p.z, nominal);
        if (y === null || Math.abs(y - 0.12) > 0.5) continue;
        for (const side of [-1, 1]) {
          let position: XY | undefined;
          // A nominal roadside offset can still be inside a wider intersecting road.
          // Search a short verge strip; omit a pole when there is no supported dry verge.
          for (let extra = 0; extra <= 6; extra += 1) {
            const x = p.x - p.tz * side * (r.width / 2 + 0.35 + extra),
              z = p.z + p.tx * side * (r.width / 2 + 0.35 + extra);
            if (
              ownership(x, z) &&
              clearLand(x, z) &&
              surface.height(x, z) === null
            ) {
              position = [x, z];
              break;
            }
          }
          if (!position) {
            out.stats.rejectedPoleOnRoad++;
            continue;
          }
          const [x, z] = position;
          out.signals.push({
            id: f.id,
            x,
            z,
            y: -0.25,
            yaw: Math.atan2(p.tx, p.tz) + (side === 1 ? Math.PI : 0),
          });
          out.collider.poles.push({ x, z, y: -0.25 });
          out.stats.signals++;
        }
        if (major && r.width >= 6) crossing(Math.max(2.5, s - 4.8), false);
        usedFeatures.add(f.id);
      }
    }
    // Sparse illustrative crossings on named arterial approaches; never in the junction centre.
    if (major && l.name && r.width >= 7 && !oneway)
      for (const j of r.junctions) {
        const q = path.closest(j[0], j[1]);
        if (q.distance > 1) continue;
        const s = q.station + j[2] + 4;
        if (
          s < path.length - 4 &&
          hash(l.id + ":" + Math.round(q.station)) < 0.22
        )
          crossing(s, false);
      }
    for (
      let global = Math.ceil(r.phase / 60) * 60 + 23;
      global < r.phase + path.length;
      global += 60
    ) {
      const s = global - r.phase;
      if (s < 4 || s > path.length - 4) continue;
      const p = path.at(s);
      if (
        !close(p.x, p.z) ||
        !ownership(p.x, p.z) ||
        nearJunction(r, p.x, p.z, 9)
      )
        continue;
      const random = hash(l.id + ":" + global),
        offset = (random - 0.5) * Math.min(3, r.width * 0.45),
        x = p.x - p.tz * offset,
        z = p.z + p.tx * offset,
        y = surface.height(x, z, nominal);
      if (
        y === null ||
        Math.abs(y - 0.12) > 0.4 ||
        crossingPositions.some((q) => Math.hypot(q[0] - x, q[1] - z) < 7)
      )
        continue;
      if (random < 0.38) {
        const radius = 0.26 + random * 0.65;
        const outer: XY[] = [],
          inner: XY[] = [];
        for (let i = 0; i < 10; i++) {
          const a = (i * Math.PI) / 5,
            radius2 = radius * (0.85 + hash(l.id + global + i) * 0.3);
          outer.push([
            x + Math.cos(a) * radius2 * 1.5,
            z + Math.sin(a) * radius2,
          ]);
          inner.push([
            x + Math.cos(a) * radius2 * 1.2,
            z + Math.sin(a) * radius2 * 0.77,
          ]);
        }
        if (polygon(outer, out.wear, y, [0.12, 0.14, 0.145])) {
          polygon(inner, out.wear, y + 0.002, [0.012, 0.02, 0.025], 0.021);
          out.stats.potholes++;
        }
      } else if (random < 0.7) {
        const a = path.at(s - 1),
          b = path.at(s + 1);
        const ps: XY[] = [
          [a.x - a.tz * (offset - 0.5), a.z + a.tx * (offset - 0.5)],
          [b.x - b.tz * (offset - 0.6), b.z + b.tx * (offset - 0.6)],
          [b.x - b.tz * (offset + 0.6), b.z + b.tx * (offset + 0.6)],
          [a.x - a.tz * (offset + 0.45), a.z + a.tx * (offset + 0.45)],
        ];
        if (polygon(ps, out.wear, y, [0.05, 0.065, 0.08])) out.stats.patches++;
      }
    }
  }
  // Raised strips only in measured dry gaps between same-name opposite one-way carriageways.
  for (const a of rows) {
    if (
      !a.l.name ||
      !["yes", "-1"].includes(a.l.tags.oneway) ||
      !["primary", "secondary", "trunk"].includes(a.l.tags.highway) ||
      a.path.closest(...(center as XY)).distance > radius
    )
      continue;
    for (let s = 18; s < a.path.length - 10; s += 18) {
      const p = a.path.at(s);
      if (!close(p.x, p.z) || nearJunction(a.r, p.x, p.z, 18)) continue;
      for (const b of rows) {
        if (
          b.l.id <= a.l.id ||
          b.l.name !== a.l.name ||
          !["yes", "-1"].includes(b.l.tags.oneway)
        )
          continue;
        const q = b.path.closest(p.x, p.z),
          gap = q.distance - (a.r.width + b.r.width) / 2;
        if (
          gap < 0.8 ||
          gap > 5 ||
          q.station < 10 ||
          q.station > b.path.length - 10 ||
          nearJunction(b.r, q.x, q.z, 18)
        )
          continue;
        const direction =
          (a.l.tags.oneway === "-1" ? -1 : 1) *
          (b.l.tags.oneway === "-1" ? -1 : 1);
        if ((p.tx * q.tx + p.tz * q.tz) * direction > -0.94) continue;
        const ux = (q.x - p.x) / q.distance,
          uz = (q.z - p.z) / q.distance,
          x = p.x + ux * (a.r.width / 2 + gap / 2),
          z = p.z + uz * (a.r.width / 2 + gap / 2),
          width = Math.min(1.6, gap - 0.45),
          length = 10;
        if (
          !ownership(x, z) ||
          !clearLand(x, z) ||
          out.medians.some((m) => Math.hypot(m.x - x, m.z - z) < 14)
        )
          continue;
        const corners: XY[] = [];
        for (const [f, t] of [
          [-1, -1],
          [1, -1],
          [1, 1],
          [-1, 1],
        ])
          corners.push([
            x + (p.tx * f * length) / 2 - (p.tz * t * width) / 2,
            z + (p.tz * f * length) / 2 + (p.tx * t * width) / 2,
          ]);
        if (
          corners.some(
            (c) =>
              !ownership(...c) ||
              surface.height(...c) !== null ||
              !clearLand(...c),
          ) ||
          surface.height(x, z) !== null
        )
          continue;
        const y = surface.height(p.x, p.z),
          y2 = surface.height(q.x, q.z);
        if (
          y === null ||
          y2 === null ||
          Math.abs(y - 0.12) > 0.4 ||
          Math.abs(y - y2) > 0.15
        )
          continue;
        out.medians.push({
          x,
          z,
          y,
          yaw: Math.atan2(p.tx, p.tz),
          width,
          length,
          source: [a.l.id, b.l.id],
        });
        out.stats.medians++;
        const top = corners.flatMap((c) => [c[0], y + 0.22, c[1]]);
        out.collider.floors.push({
          positions: top,
          indices: [0, 1, 2, 0, 2, 3],
          color: "",
        });
        break;
      }
    }
  }
  return out;
}
