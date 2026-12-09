import type { SectorData } from "../types";
/** Samples only accepted road triangles; vertical selection preserves over/underpasses. */
export class RoadSurface {
  private grid = new Map<string, number[][]>();
  constructor(data: SectorData) {
    for (const layer of data.roadMesh ?? []) {
      const p = layer.positions,
        ix = layer.indices;
      for (let i = 0; i < (ix?.length ?? p.length / 3); i += 3) {
        const t: number[] = [];
        for (let j = 0; j < 3; j++) {
          const k = (ix?.[i + j] ?? i + j) * 3;
          t.push(p[k], p[k + 1], p[k + 2]);
        }
        if (
          Math.abs(
            (t[3] - t[0]) * (t[8] - t[2]) - (t[6] - t[0]) * (t[5] - t[2]),
          ) < 1e-8
        )
          continue;
        for (
          let x = Math.floor(Math.min(t[0], t[3], t[6]) / 25);
          x <= Math.floor(Math.max(t[0], t[3], t[6]) / 25);
          x++
        )
          for (
            let z = Math.floor(Math.min(t[2], t[5], t[8]) / 25);
            z <= Math.floor(Math.max(t[2], t[5], t[8]) / 25);
            z++
          ) {
            const k = `${x}:${z}`;
            if (!this.grid.has(k)) this.grid.set(k, []);
            this.grid.get(k)!.push(t);
          }
      }
    }
  }
  height(x: number, z: number, near = 0.12): number | null {
    let best: number | null = null;
    for (const t of this.grid.get(
      `${Math.floor(x / 25)}:${Math.floor(z / 25)}`,
    ) ?? []) {
      const den = (t[5] - t[8]) * (t[0] - t[6]) + (t[6] - t[3]) * (t[2] - t[8]);
      const a = ((t[5] - t[8]) * (x - t[6]) + (t[6] - t[3]) * (z - t[8])) / den,
        b = ((t[8] - t[2]) * (x - t[6]) + (t[0] - t[6]) * (z - t[8])) / den,
        c = 1 - a - b;
      if (Math.min(a, b, c) < -1e-6) continue;
      const y = a * t[1] + b * t[4] + c * t[7];
      if (best === null || Math.abs(y - near) < Math.abs(best - near)) best = y;
    }
    return best;
  }
}
export class RoadPath {
  distances = [0];
  length = 0;
  constructor(public points: number[][]) {
    for (let i = 1; i < points.length; i++) {
      this.length += Math.hypot(
        points[i][0] - points[i - 1][0],
        points[i][1] - points[i - 1][1],
      );
      this.distances.push(this.length);
    }
  }
  at(s: number) {
    s = Math.max(0, Math.min(this.length, s));
    let lo = 0,
      hi = this.distances.length - 2;
    while (lo < hi) {
      const m = (lo + hi) >> 1;
      if (this.distances[m + 1] < s) lo = m + 1;
      else hi = m;
    }
    const i = lo,
      a = this.points[i],
      b = this.points[i + 1],
      d = this.distances[i + 1] - this.distances[i] || 1,
      f = (s - this.distances[i]) / d;
    return {
      x: a[0] + (b[0] - a[0]) * f,
      z: a[1] + (b[1] - a[1]) * f,
      tx: (b[0] - a[0]) / d,
      tz: (b[1] - a[1]) / d,
    };
  }
  closest(x: number, z: number) {
    let best = Infinity,
      station = 0;
    for (let i = 1; i < this.points.length; i++) {
      const a = this.points[i - 1],
        b = this.points[i],
        dx = b[0] - a[0],
        dz = b[1] - a[1],
        d = dx * dx + dz * dz;
      const f = Math.max(
          0,
          Math.min(1, ((x - a[0]) * dx + (z - a[1]) * dz) / (d || 1)),
        ),
        dist = Math.hypot(x - a[0] - dx * f, z - a[1] - dz * f);
      if (dist < best) {
        best = dist;
        station = this.distances[i - 1] + Math.sqrt(d) * f;
      }
    }
    return { distance: best, station, ...this.at(station) };
  }
}
export function hash(text: string) {
  let h = 2166136261;
  for (let i = 0; i < text.length; i++)
    h = Math.imul(h ^ text.charCodeAt(i), 16777619);
  return (h >>> 0) / 4294967296;
}
