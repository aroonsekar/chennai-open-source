import type { SectorData } from "../world/types";
import type { Ground } from "./vehicle";
import type { Point } from "./network";
type Triangle = [
  number,
  number,
  number,
  number,
  number,
  number,
  number,
  number,
  number,
];
type Building = { rings: Point[][]; bottom: number; top: number };
const key = (x: number, z: number) =>
  `${Math.floor(x / 25)}:${Math.floor(z / 25)}`;
function inRing(x: number, z: number, ring: Point[]) {
  let inside = false;
  for (let i = 0, j = ring.length - 1; i < ring.length; j = i++) {
    const a = ring[i],
      b = ring[j];
    if (
      a[1] > z !== b[1] > z &&
      x < ((b[0] - a[0]) * (z - a[1])) / (b[1] - a[1]) + a[0]
    )
      inside = !inside;
  }
  return inside;
}
export function inPolygon(x: number, z: number, rings: Point[][]) {
  return inRing(x, z, rings[0]) && !rings.slice(1).some((r) => inRing(x, z, r));
}
function edgeDistance(x: number, z: number, a: Point, b: Point) {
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
}
class Tile {
  triangles = new Map<string, Triangle[]>();
  buildings = new Map<string, Building[]>();
  constructor(data: SectorData, origin: Point) {
    const ox = data.origin[0] - origin[0],
      oz = origin[1] - data.origin[1];
    const add = <T>(
      map: Map<string, T[]>,
      item: T,
      x0: number,
      z0: number,
      x1: number,
      z1: number,
    ) => {
      for (let x = Math.floor(x0 / 25); x <= Math.floor(x1 / 25); x++)
        for (let z = Math.floor(z0 / 25); z <= Math.floor(z1 / 25); z++) {
          const k = `${x}:${z}`;
          if (!map.has(k)) map.set(k, []);
          map.get(k)!.push(item);
        }
    };
    for (const mesh of data.roadMesh ?? []) {
      const p = mesh.positions,
        index = mesh.indices;
      for (let i = 0; i < (index?.length ?? p.length / 3); i += 3) {
        const t = [] as number[];
        for (let j = 0; j < 3; j++) {
          const n = (index?.[i + j] ?? i + j) * 3;
          t.push(p[n] + ox, p[n + 1], p[n + 2] + oz);
        }
        const tri = t as Triangle;
        add(
          this.triangles,
          tri,
          Math.min(t[0], t[3], t[6]),
          Math.min(t[2], t[5], t[8]),
          Math.max(t[0], t[3], t[6]),
          Math.max(t[2], t[5], t[8]),
        );
      }
    }
    for (const b of [...data.buildings, ...(data.buildingParts ?? [])]) {
      const rings = b.rings.map((r) =>
          r.map(([x, z]) => [x + ox, z + oz] as Point),
        ),
        item = {
          rings,
          bottom:
            b.min_height ??
            (b.type === "roof" ? Math.max(0, b.height - 0.3) : 0),
          top: b.height,
        };
      const outer = rings[0];
      add(
        this.buildings,
        item,
        Math.min(...outer.map((p) => p[0])) - 1,
        Math.min(...outer.map((p) => p[1])) - 1,
        Math.max(...outer.map((p) => p[0])) + 1,
        Math.max(...outer.map((p) => p[1])) + 1,
      );
    }
  }
}
export class RoadSurface implements Ground {
  readonly tiles = new Map<string, Tile>();
  constructor(
    readonly origin: Point,
    readonly boundary: Point[][],
  ) {}
  sync(ids: Iterable<string>, cache: Map<string, SectorData>) {
    const wanted = new Set(ids);
    for (const id of this.tiles.keys())
      if (!wanted.has(id)) this.tiles.delete(id);
    for (const id of wanted)
      if (!this.tiles.has(id) && cache.has(id))
        this.tiles.set(id, new Tile(cache.get(id)!, this.origin));
  }
  height(x: number, z: number, near: number) {
    if (!inPolygon(x, z, this.boundary)) return null;
    let best: number | null = null,
      distance = Infinity;
    const k = key(x, z);
    for (const tile of this.tiles.values())
      for (const t of tile.triangles.get(k) ?? []) {
        const ax = t[0],
          az = t[2],
          bx = t[3],
          bz = t[5],
          cx = t[6],
          cz = t[8],
          den = (bz - cz) * (ax - cx) + (cx - bx) * (az - cz);
        if (Math.abs(den) < 1e-10) continue;
        const a = ((bz - cz) * (x - cx) + (cx - bx) * (z - cz)) / den,
          b = ((cz - az) * (x - cx) + (ax - cx) * (z - cz)) / den,
          c = 1 - a - b;
        if (Math.min(a, b, c) < -1e-7) continue;
        const y = a * t[1] + b * t[4] + c * t[7],
          d = Math.abs(y - near);
        if (d < distance && d < 1.2) {
          best = y;
          distance = d;
        }
      }
    return best;
  }
  blocked(x: number, z: number, y: number) {
    const k = key(x, z);
    for (const tile of this.tiles.values())
      for (const b of tile.buildings.get(k) ?? []) {
        if (b.top < y + 0.2 || b.bottom > y + 2.4) continue;
        if (inPolygon(x, z, b.rings)) return true;
        for (const ring of b.rings)
          for (let i = 1; i < ring.length; i++)
            if (edgeDistance(x, z, ring[i - 1], ring[i]) < 0.88) return true;
      }
    return false;
  }
  roof(x: number, z: number) {
    let y = 0;
    for (const tile of this.tiles.values())
      for (const b of tile.buildings.get(key(x, z)) ?? [])
        if (inPolygon(x, z, b.rings)) y = Math.max(y, b.top);
    return y;
  }
}
