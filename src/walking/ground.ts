import * as T from "three";
import type { SectorData, Ring, TriangleLayer } from "../world/types";
import { inPolygon } from "../driving/surface";
import type { Point } from "../driving/network";
import { BODY, type WalkGround } from "./controller";
type Triangle = number[];
type Obstacle = { rings: Point[][]; bottom: number; top: number };
const key = (x: number, z: number) =>
  `${Math.floor(x / 20)}:${Math.floor(z / 20)}`;
const distance = (x: number, z: number, a: Point, b: Point) => {
  const dx = b[0] - a[0],
    dz = b[1] - a[1],
    t = Math.max(
      0,
      Math.min(
        1,
        ((x - a[0]) * dx + (z - a[1]) * dz) / (dx * dx + dz * dz || 1),
      ),
    );
  return Math.hypot(x - a[0] - dx * t, z - a[1] - dz * t);
};
class Cell {
  decor: SectorData["roadDecorCollision"];
  floors = new Map<string, Triangle[]>();
  walls = new Map<string, Obstacle[]>();
  waters = new Map<string, Point[][][]>();
  constructor(data: SectorData, origin: Point) {
    this.decor = data.roadDecorCollision;
    const ox = data.origin[0] - origin[0],
      oz = origin[1] - data.origin[1];
    const add = <V>(map: Map<string, V[]>, value: V, bounds: number[]) => {
      for (
        let x = Math.floor(bounds[0] / 20);
        x <= Math.floor(bounds[2] / 20);
        x++
      )
        for (
          let z = Math.floor(bounds[1] / 20);
          z <= Math.floor(bounds[3] / 20);
          z++
        ) {
          const k = `${x}:${z}`;
          if (!map.has(k)) map.set(k, []);
          map.get(k)!.push(value);
        }
    };
    const shifted = (rings: Ring[]) =>
      rings.map((r) => r.map(([x, z]) => [x + ox, z + oz] as Point));
    const bounds = (r: Point[], margin = 0) => [
      Math.min(...r.map((p) => p[0])) - margin,
      Math.min(...r.map((p) => p[1])) - margin,
      Math.max(...r.map((p) => p[0])) + margin,
      Math.max(...r.map((p) => p[1])) + margin,
    ];
    const triangles = (layer: TriangleLayer) => {
      const p = layer.positions,
        ix = layer.indices;
      for (let i = 0; i < (ix?.length ?? p.length / 3); i += 3) {
        const t: number[] = [];
        for (let j = 0; j < 3; j++) {
          const n = (ix?.[i + j] ?? i + j) * 3;
          t.push(p[n] + ox, p[n + 1], p[n + 2] + oz);
        }
        add(this.floors, t, [
          Math.min(t[0], t[3], t[6]),
          Math.min(t[2], t[5], t[8]),
          Math.max(t[0], t[3], t[6]),
          Math.max(t[2], t[5], t[8]),
        ]);
      }
    };
    const polygon = (rings: Ring[], height: number) => {
      const contour = rings[0].map((p) => new T.Vector2(p[0], p[1])),
        holes = rings
          .slice(1)
          .map((r) => r.map((p) => new T.Vector2(p[0], p[1]))),
        faces = T.ShapeUtils.triangulateShape(contour, holes),
        vertices = [...contour, ...holes.flat()];
      triangles({
        positions: vertices.flatMap((p) => [p.x, height, p.y]),
        indices: faces.flat(),
        color: "",
      });
    };
    for (const layer of [...(data.terrainMesh ?? []), ...(data.roadMesh ?? [])])
      triangles(layer);
    if (!data.terrainMesh)
      for (const rings of data.terrainSurface ?? data.coverage ?? [])
        polygon(rings, -0.25);
    for (const [i, s] of data.surfaces.entries()) {
      if (s.kind === "water") {
        const rings = shifted(s.rings);
        add(this.waters, rings, bounds(rings[0]));
        continue;
      }
      if (s.kind === "roads" && data.roadMesh) continue;
      if (!s.elevations)
        for (const rings of data.groundSurfaceCuts?.[String(i)] ?? [s.rings])
          polygon(rings, s.height);
    }
    for (const layer of data.roadDecorCollision?.floors ?? []) triangles(layer);
    for (const pole of data.roadDecorCollision?.poles ?? []) {
      const rings: Point[][] = [
        [
          [pole.x + ox - 0.075, pole.z + oz - 0.075],
          [pole.x + ox + 0.075, pole.z + oz - 0.075],
          [pole.x + ox + 0.075, pole.z + oz + 0.075],
          [pole.x + ox - 0.075, pole.z + oz + 0.075],
          [pole.x + ox - 0.075, pole.z + oz - 0.075],
        ],
      ];
      add(
        this.walls,
        { rings, bottom: pole.y, top: pole.y + 3.4 },
        bounds(rings[0], 1),
      );
    }
    for (const b of [...data.buildings, ...(data.buildingParts ?? [])]) {
      const rings = shifted(b.rings);
      add(
        this.walls,
        {
          rings,
          bottom: b.min_height ?? (b.type === "roof" ? b.height - 0.3 : 0),
          top: b.height,
        },
        bounds(rings[0], 1),
      );
    }
  }
}
export class WalkingGround implements WalkGround {
  readonly cells = new Map<string, Cell>();
  constructor(
    readonly origin: Point,
    readonly boundary: Point[][],
  ) {}
  sync(ids: Iterable<string>, cache: Map<string, SectorData>) {
    const wanted = new Set(ids);
    for (const id of this.cells.keys())
      if (!wanted.has(id)) this.cells.delete(id);
    for (const id of wanted)
      if (
        cache.has(id) &&
        (!this.cells.has(id) ||
          this.cells.get(id)!.decor !== cache.get(id)!.roadDecorCollision)
      )
        this.cells.set(id, new Cell(cache.get(id)!, this.origin));
  }
  floor(x: number, z: number, feet: number) {
    if (!inPolygon(x, z, this.boundary)) return null;
    const k = key(x, z);
    let best: number | null = null;
    for (const c of this.cells.values())
      for (const t of c.floors.get(k) ?? []) {
        const den =
          (t[5] - t[8]) * (t[0] - t[6]) + (t[6] - t[3]) * (t[2] - t[8]);
        if (Math.abs(den) < 1e-9) continue;
        const a =
            ((t[5] - t[8]) * (x - t[6]) + (t[6] - t[3]) * (z - t[8])) / den,
          b = ((t[8] - t[2]) * (x - t[6]) + (t[0] - t[6]) * (z - t[8])) / den,
          d = 1 - a - b;
        if (Math.min(a, b, d) < -1e-7) continue;
        const y = a * t[1] + b * t[4] + d * t[7];
        if (y <= feet + BODY.step && (best === null || y > best)) best = y;
      }
    // Bridges can pass above water; ordinary low ground in a water polygon cannot.
    if (best !== null && best < 0.5)
      for (const c of this.cells.values())
        for (const rings of c.waters.get(k) ?? [])
          if (inPolygon(x, z, rings)) return null;
    return best;
  }
  blocked(x: number, z: number, feet: number, radius: number, height: number) {
    for (const c of this.cells.values())
      for (const b of c.walls.get(key(x, z)) ?? []) {
        if (b.top <= feet + 0.06 || b.bottom >= feet + height) continue;
        if (inPolygon(x, z, b.rings)) return true;
        for (const r of b.rings)
          for (let i = 1; i < r.length; i++)
            if (distance(x, z, r[i - 1], r[i]) < radius) return true;
      }
    return false;
  }
  roof(x: number, z: number) {
    let result = 0;
    for (const c of this.cells.values())
      for (const b of c.walls.get(key(x, z)) ?? [])
        if (inPolygon(x, z, b.rings)) result = Math.max(result, b.top);
    return result;
  }
}
