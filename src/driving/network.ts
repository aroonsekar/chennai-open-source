export type Point = [number, number];
export interface Stop {
  node: number;
  way: number;
  name: string;
  area: string;
  xy: Point;
  source_way: string;
  height?: number;
}
export interface NetworkData {
  version: number;
  origin: Point;
  nodes: Point[];
  elevations?: number[];
  edges: [number, number, number, number][];
  ways: {
    id: string;
    name: string;
    width: number;
    oneway: number;
    highway: string;
  }[];
  stops: Stop[];
  intro: number[];
  spawn: { x: number; z: number; yaw: number };
  boundary: Point[][];
}
export interface Route {
  points: Point[];
  length: number;
  nodes: number[];
}
class Heap {
  values: [number, number][] = [];
  push(node: number, cost: number) {
    let i = this.values.length;
    this.values.push([node, cost]);
    while (i) {
      const p = (i - 1) >> 1;
      if (this.values[p][1] <= cost) break;
      this.values[i] = this.values[p];
      i = p;
    }
    this.values[i] = [node, cost];
  }
  pop() {
    const result = this.values[0],
      last = this.values.pop()!;
    if (this.values.length) {
      let i = 0;
      while (i * 2 + 1 < this.values.length) {
        let c = i * 2 + 1;
        if (
          c + 1 < this.values.length &&
          this.values[c + 1][1] < this.values[c][1]
        )
          c++;
        if (this.values[c][1] >= last[1]) break;
        this.values[i] = this.values[c];
        i = c;
      }
      this.values[i] = last;
    }
    return result;
  }
}
export class Network {
  readonly adjacent: { to: number; distance: number }[][];
  readonly grid = new Map<string, number[]>();
  constructor(readonly data: NetworkData) {
    if (data.version !== 1 || data.nodes.length < 2 || data.stops.length < 2)
      throw Error("Invalid Chennai navigation data");
    this.adjacent = data.nodes.map(() => []);
    data.edges.forEach(([a, b, way, d], i) => {
      const p = data.nodes[a],
        q = data.nodes[b];
      if (!p || !q || !data.ways[way]) throw Error("Invalid source edge");
      const length = Math.hypot(p[0] - q[0], p[1] - q[1]);
      if (d >= 0) this.adjacent[a].push({ to: b, distance: length });
      if (d <= 0) this.adjacent[b].push({ to: a, distance: length });
      for (
        let x = Math.floor(Math.min(p[0], q[0]) / 100);
        x <= Math.floor(Math.max(p[0], q[0]) / 100);
        x++
      )
        for (
          let z = Math.floor(Math.min(p[1], q[1]) / 100);
          z <= Math.floor(Math.max(p[1], q[1]) / 100);
          z++
        ) {
          const key = `${x}:${z}`;
          if (!this.grid.has(key)) this.grid.set(key, []);
          this.grid.get(key)!.push(i);
        }
    });
  }
  nearby(x: number, z: number, radius = 150) {
    const result = new Set<number>();
    for (
      let ix = Math.floor((x - radius) / 100);
      ix <= Math.floor((x + radius) / 100);
      ix++
    )
      for (
        let iz = Math.floor((z - radius) / 100);
        iz <= Math.floor((z + radius) / 100);
        iz++
      )
        for (const i of this.grid.get(`${ix}:${iz}`) ?? []) result.add(i);
    return result;
  }
  nearest(x: number, z: number, height = 0.12) {
    let best = { edge: -1, t: 0, x: 0, z: 0, distance: Infinity };
    for (const i of this.nearby(x, z, 200)) {
      const [a, b] = this.data.edges[i],
        p = this.data.nodes[a],
        q = this.data.nodes[b],
        dx = q[0] - p[0],
        dz = q[1] - p[1],
        t = Math.max(
          0,
          Math.min(
            1,
            ((x - p[0]) * dx + (z - p[1]) * dz) / (dx * dx + dz * dz),
          ),
        ),
        nx = p[0] + t * dx,
        nz = p[1] + t * dz,
        distance = Math.hypot(nx - x, nz - z);
      if (
        this.data.elevations &&
        Math.abs(
          this.data.elevations[a] * (1 - t) +
            this.data.elevations[b] * t -
            height,
        ) > 1.2
      )
        continue;
      if (distance < best.distance)
        best = { edge: i, t, x: nx, z: nz, distance };
    }
    return best.edge < 0 ? null : best;
  }
  route(x: number, z: number, target: number, height = 0.12): Route | null {
    const nearest = this.nearest(x, z, height);
    if (!nearest || nearest.distance > 40 || !this.data.nodes[target])
      return null;
    const [a, b, , direction] = this.data.edges[nearest.edge],
      p = this.data.nodes[a],
      q = this.data.nodes[b],
      len = Math.hypot(p[0] - q[0], p[1] - q[1]);
    const costs = new Map<number, number>(),
      previous = new Map<number, number>(),
      heap = new Heap(),
      goal = this.data.nodes[target];
    const heuristic = (i: number) =>
      Math.hypot(
        this.data.nodes[i][0] - goal[0],
        this.data.nodes[i][1] - goal[1],
      );
    for (const [i, cost] of [
      ...(direction <= 0 ? [[a, len * nearest.t]] : []),
      ...(direction >= 0 ? [[b, len * (1 - nearest.t)]] : []),
    ]) {
      costs.set(i, cost);
      heap.push(i, cost + heuristic(i));
    }
    let found = false;
    while (heap.values.length) {
      const [at, priority] = heap.pop();
      if (priority > (costs.get(at) ?? Infinity) + heuristic(at) + 1e-7)
        continue;
      if (at === target) {
        found = true;
        break;
      }
      for (const e of this.adjacent[at]) {
        const cost = costs.get(at)! + e.distance;
        if (cost < (costs.get(e.to) ?? Infinity)) {
          costs.set(e.to, cost);
          previous.set(e.to, at);
          heap.push(e.to, cost + heuristic(e.to));
        }
      }
    }
    if (!found) return null;
    const chain = [target];
    while (previous.has(chain[0])) chain.unshift(previous.get(chain[0])!);
    const points: Point[] = [
      [x, z],
      [nearest.x, nearest.z],
      ...chain.map((n) => this.data.nodes[n]),
    ].filter(
      (p, i, all) =>
        i === 0 ||
        Math.hypot(p[0] - all[i - 1][0], p[1] - all[i - 1][1]) > 0.001,
    ) as Point[];
    return {
      points,
      nodes: chain,
      length: nearest.distance + costs.get(target)!,
    };
  }
}
export function guidance(route: Route, x: number, z: number, lookahead = 10) {
  let best = Infinity,
    index = 0,
    t = 0;
  const p = route.points;
  if (p.length === 1)
    return {
      distance: 0,
      offRoute: Math.hypot(x - p[0][0], z - p[0][1]),
      next: p[0],
    };
  for (let i = 0; i < p.length - 1; i++) {
    const a = p[i],
      b = p[i + 1],
      dx = b[0] - a[0],
      dz = b[1] - a[1],
      u = Math.max(
        0,
        Math.min(1, ((x - a[0]) * dx + (z - a[1]) * dz) / (dx * dx + dz * dz)),
      ),
      d = Math.hypot(x - a[0] - dx * u, z - a[1] - dz * u);
    if (d < best) {
      best = d;
      index = i;
      t = u;
    }
  }
  let distance = 0,
    next = p[p.length - 1],
    left = lookahead;
  for (let i = index; i < p.length - 1; i++) {
    const start: Point =
        i === index
          ? [
              p[i][0] + (p[i + 1][0] - p[i][0]) * t,
              p[i][1] + (p[i + 1][1] - p[i][1]) * t,
            ]
          : p[i],
      len = Math.hypot(p[i + 1][0] - start[0], p[i + 1][1] - start[1]);
    distance += len;
    if (left >= 0) {
      if (left <= len) {
        next = [
          start[0] + ((p[i + 1][0] - start[0]) * left) / (len || 1),
          start[1] + ((p[i + 1][1] - start[1]) * left) / (len || 1),
        ];
        left = -1;
      } else left -= len;
    }
  }
  return { distance, offRoute: best, next };
}
