import { test } from "node:test";
import assert from "node:assert/strict";
import fs from "node:fs";
import { Network, guidance, type NetworkData } from "../src/driving/network";
import { ChennaiRide } from "../src/driving/ride";
import { Vehicle } from "../src/driving/vehicle";
import { RoadSurface } from "../src/driving/surface";
import type { SectorData } from "../src/world/types";
const data = JSON.parse(
    fs.readFileSync("public/world/gameplay/network.json", "utf8"),
  ) as NetworkData,
  network = new Network(data);
test("real Chennai ride requires stopped proximity, follows a source route and rewards exactly once", () => {
  const r = new ChennaiRide(network, { earnings: 50, trips: 1 }, () => 0),
    [x, z] = r.stop.xy;
  assert.equal(r.interact(x + 6, z, 0), false);
  assert.equal(r.interact(x, z, 1), false);
  assert.equal(r.interact(x, z, NaN), false);
  assert.equal(r.interact(x, z, 0, 5.12), false);
  assert.equal(r.interact(x, z, 0), "boarded");
  assert.notEqual(r.target, r.pickup);
  assert.ok(r.route!.length > 70);
  assert.ok(r.route!.length < 200);
  const end = r.stop.xy;
  assert.equal(r.interact(x, z, 0), false);
  assert.equal(r.interact(...end, 0), "paid");
  const paid = { ...r.save };
  assert.equal(r.interact(...end, 0), false);
  assert.equal(r.interact(...end, 0), false);
  assert.deepEqual(r.save, paid);
  r.update(2);
  assert.equal(r.phase, "pickup");
  assert.equal(r.interact(...end, 0), "boarded");
  assert.deepEqual(r.save, paid);
  assert.notEqual(r.target, r.pickup);
});
test("all game stops have a legal directed route to and from the introduction", () => {
  const start = data.stops[0];
  const reverse = network.adjacent.map(() => [] as number[]);
  network.adjacent.forEach((es, i) => es.forEach((e) => reverse[e.to].push(i)));
  const reach = (back: boolean) => {
    const seen = new Set([start.node]),
      queue = [start.node];
    for (let head = 0; head < queue.length; head++)
      for (const n of back
        ? reverse[queue[head]]
        : network.adjacent[queue[head]].map((e) => e.to))
        if (!seen.has(n)) {
          seen.add(n);
          queue.push(n);
        }
    return seen;
  };
  const outward = reach(false),
    inward = reach(true);
  for (const stop of data.stops)
    assert.ok(outward.has(stop.node) && inward.has(stop.node));
  for (let i = 0; i < data.stops.length; i += 17) {
    const s = data.stops[i],
      a = network.route(...start.xy, s.node),
      b = network.route(...s.xy, start.node);
    assert.ok(a && b, `Unreachable ${s.name}`);
    for (const path of [a, b])
      for (let j = 1; j < path!.nodes.length; j++)
        assert.ok(
          network.adjacent[path!.nodes[j - 1]].some(
            (e) => e.to === path!.nodes[j],
          ),
          "Navigation used a prohibited reverse edge",
        );
  }
});
test("directed router cannot shortcut an unconnected crossing or reverse a one-way", () => {
  const small: NetworkData = {
    version: 1,
    origin: [0, 0],
    nodes: [
      [0, 0],
      [50, 0],
      [100, 0],
      [100, 50],
      [0, 50],
      [50, -20],
      [50, 20],
    ],
    elevations: [0.12, 0.12, 0.12, 0.12, 0.12, 5.12, 5.12],
    edges: [
      [0, 1, 0, 1],
      [1, 2, 0, 1],
      [2, 3, 0, 0],
      [3, 4, 0, 0],
      [4, 0, 0, 0],
      [5, 6, 0, 0],
    ],
    ways: [
      {
        id: "w1",
        name: "test source",
        width: 6,
        oneway: 1,
        highway: "residential",
      },
    ],
    stops: [
      {
        node: 0,
        way: 0,
        name: "A",
        area: "Test",
        xy: [0, 0],
        source_way: "w1",
      },
      {
        node: 2,
        way: 0,
        name: "B",
        area: "Test",
        xy: [100, 0],
        source_way: "w1",
      },
    ],
    intro: [0, 1],
    spawn: { x: 0, z: 0, yaw: 0 },
    boundary: [
      [
        [0, 0],
        [100, 0],
        [100, 100],
        [0, 100],
        [0, 0],
      ],
    ],
  };
  const n = new Network(small),
    r = n.route(50, 0, 0)!;
  assert.ok(r.length >= 199);
  assert.equal(n.route(50, -10, 0, 5.12), null);
  assert.equal(guidance(r, 50, 0).distance, r.length);
});
test("actual road triangles retain bridge/underpass height separation and source-building collision", () => {
  const d = {
    id: "tile",
    origin: [0, 0],
    buildings: [
      {
        id: "wall",
        rings: [
          [
            [2, -2],
            [4, -2],
            [4, 2],
            [2, 2],
            [2, -2],
          ],
        ],
        height: 8,
        height_source: "tag",
        color_index: 0,
      },
    ],
    roadMesh: [
      {
        color: "#888",
        positions: [-10, 0, -10, 10, 0, -10, 10, 0, 10, -10, 0, 10],
        indices: [0, 1, 2, 0, 2, 3],
      },
      {
        color: "#888",
        positions: [-10, 5, -10, 10, 5, -10, 10, 5, 10, -10, 5, 10],
        indices: [0, 1, 2, 0, 2, 3],
      },
    ],
    surfaces: [],
    lines: [],
    trees: [],
    bounds: [-10, -10, 10, 10],
  } as unknown as SectorData;
  const s = new RoadSurface(
    [0, 0],
    [
      [
        [-20, -20],
        [20, -20],
        [20, 20],
        [-20, 20],
        [-20, -20],
      ],
    ],
  );
  s.sync(["tile"], new Map([["tile", d]]));
  assert.equal(s.height(0, 0, 0), 0);
  assert.equal(s.height(0, 0, 5), 5);
  assert.equal(s.height(0, 0, 2.5), null);
  assert.equal(s.height(11, 0, 0), null);
  assert.equal(s.blocked(3, 0, 0), true);
  assert.equal(s.blocked(0, 0, 0), false);
  assert.equal(s.blocked(3, 0, 10), false);
  s.sync([], new Map());
  assert.equal(s.height(0, 0, 0), null);
});
test("vehicle uses bounded simulation, stops at road edges and can reverse away", () => {
  const g = {
    height: (x: number, z: number) =>
      Math.abs(x) < 3 && z >= -5 && z < 10 ? 0 : null,
    blocked: () => false,
  };
  const v = new Vehicle({ x: 0, z: 5, yaw: 0 });
  const input = {
    forward: true,
    back: false,
    left: false,
    right: false,
    brake: false,
  };
  for (let i = 0; i < 400; i++) v.step(1 / 60, input, g);
  assert.ok(v.z >= -4.01);
  assert.ok(v.collisions > 0);
  input.forward = false;
  input.back = true;
  for (let i = 0; i < 50; i++) v.step(1 / 60, input, g);
  assert.ok(v.z > -3);
  const a = new Vehicle({ x: 0, z: 5, yaw: 0 }),
    b = new Vehicle({ x: 0, z: 5, yaw: 0 });
  for (let i = 0; i < 60; i++)
    a.step(1 / 60, { ...input, back: false, forward: true }, g);
  for (let i = 0; i < 30; i++)
    b.step(1 / 30, { ...input, back: false, forward: true }, g);
  assert.ok(Math.abs(a.z - b.z) < 0.001);
});
test("saved totals never resume an inconsistent passenger", () => {
  const r = new ChennaiRide(network, {
    earnings: 100,
    trips: 3,
    phase: "riding",
  });
  assert.equal(r.phase, "pickup");
  assert.deepEqual(r.save, { earnings: 100, trips: 3 });
  assert.deepEqual(new ChennaiRide(network, { earnings: -1, trips: 2 }).save, {
    earnings: 0,
    trips: 0,
  });
});
