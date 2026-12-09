import { test } from "node:test";
import assert from "node:assert/strict";
import { Walker, BODY, type WalkGround } from "../src/walking/controller";
import { WalkingGround } from "../src/walking/ground";
import type { SectorData } from "../src/world/types";
const flat: WalkGround = { floor: () => 0, blocked: () => false };
const still = { x: 0, z: 0, sprint: false, jump: false };
test("character is human sized; diagonal movement cannot exceed run speed; integration stays stable across frame rates", () => {
  assert.equal(BODY.height, 1.72);
  const positions = [];
  for (const fps of [30, 60, 120]) {
    const w = new Walker(0, 0, 0);
    for (let i = 0; i < fps * 2; i++)
      w.step(1 / fps, { x: 1, z: 1, sprint: true, jump: false }, flat);
    assert.ok(w.speed <= BODY.sprint + 1e-8);
    positions.push(w.distance);
  }
  assert.ok(Math.max(...positions) - Math.min(...positions) < 0.02);
});
test("jump leaves ground, cannot repeat by holding, lands without penetration; capped long frame and wall sliding", () => {
  const w = new Walker(0, 0, 0);
  let max = 0;
  for (let i = 0; i < 180; i++) {
    w.step(1 / 120, { ...still, jump: true }, flat);
    max = Math.max(max, w.y);
  }
  assert.ok(max > 0.7 && max < 1);
  assert.equal(w.jumps, 1);
  assert.equal(w.y, 0);
  assert.equal(w.grounded, true);
  const wall: WalkGround = {
    floor: () => 0,
    blocked: (x, _z, _y, r) => x + r >= 1,
  };
  for (let i = 0; i < 240; i++)
    w.step(1 / 120, { ...still, x: 1, z: 1, sprint: true }, wall);
  assert.ok(w.x < 1 - BODY.radius);
  assert.ok(w.z > 4);
  assert.ok(w.collisions > 0);
  const before = w.distance;
  w.step(10, { ...still, z: 1, sprint: true }, flat);
  assert.ok(w.distance - before <= BODY.sprint * 0.2 + 1e-7);
});
test("walking ground retains polygon holes, water exclusion, bridge levels and elevated building clearance", () => {
  const d: SectorData = {
    id: "fixture",
    origin: [0, 0],
    bounds: [0, -20, 20, 0],
    terrainSurface: [
      [
        [
          [0, 0],
          [20, 0],
          [20, 20],
          [0, 20],
          [0, 0],
        ],
        [
          [8, 8],
          [8, 12],
          [12, 12],
          [12, 8],
          [8, 8],
        ],
      ],
    ],
    roadMesh: [
      {
        positions: [0, 4, 0, 10, 4, 0, 0, 4, 10, 10, 4, 0, 10, 4, 10, 0, 4, 10],
        color: "",
      },
    ],
    surfaces: [
      {
        kind: "water",
        rings: [
          [
            [1, 1],
            [4, 1],
            [4, 4],
            [1, 4],
            [1, 1],
          ],
        ],
        height: 0,
        color: "",
      },
    ],
    buildings: [
      {
        id: "roof",
        rings: [
          [
            [14, 1],
            [17, 1],
            [17, 4],
            [14, 4],
            [14, 1],
          ],
        ],
        min_height: 3,
        height: 5,
        height_source: "test",
        color_index: 0,
      },
    ],
    lines: [],
    trees: [],
  };
  const g = new WalkingGround(
    [0, 0],
    [
      [
        [0, 0],
        [20, 0],
        [20, 20],
        [0, 20],
        [0, 0],
      ],
    ],
  );
  g.sync(["fixture"], new Map([["fixture", d]]));
  assert.equal(g.floor(6, 6, 0), -0.25);
  assert.equal(g.floor(10, 10, 0), null);
  assert.equal(g.floor(2, 2, 0), null);
  assert.equal(g.floor(2, 2, 4), 4);
  assert.equal(g.blocked(15, 2, 0, 0.29, 1.72), false);
  assert.equal(g.blocked(15, 2, 2, 0.29, 1.72), true);
  g.sync([], new Map());
  assert.equal(g.floor(6, 6, 0), null);
});
test("walker stops at unloaded or water boundary and can reverse; cannot cross a solid wall during a jump", () => {
  const ground: WalkGround = {
      floor: (x) => (x < 1 ? 0 : null),
      blocked: () => false,
    },
    w = new Walker(0, 0, 0);
  for (let i = 0; i < 120; i++) w.step(1 / 60, { ...still, x: 1 }, ground);
  assert.ok(w.x < 1);
  for (let i = 0; i < 60; i++) w.step(1 / 60, { ...still, x: -1 }, ground);
  assert.ok(w.x < 0);
  const wall: WalkGround = {
    floor: () => 0,
    blocked: (x, _z, y, r, height) => x + r > 0.5 && y < 3 && y + height > 0,
  };
  const b = new Walker(0, 0, 0);
  for (let i = 0; i < 120; i++)
    b.step(1 / 120, { ...still, x: 1, jump: true }, wall);
  assert.ok(b.x <= 0.5 - BODY.radius);
  assert.ok(b.collisions > 0);
});
import * as T from "three";
import { Courier } from "../src/walking/character";
test("courier render scale agrees with collision height and LOD removes geometry without changing metre scale", () => {
  const c = new Courier(new T.Scene());
  const counts = [];
  for (const [level, distance] of [
    [0, 5],
    [1, 20],
    [2, 40],
  ]) {
    c.update(0, 0, true, 0, distance, 0);
    assert.equal(c.lod, level);
    const g = c.levels[level],
      bounds = new T.Box3().setFromObject(g);
    assert.ok(Math.abs(bounds.max.y - BODY.height) < 0.04);
    let triangles = 0;
    g.traverse((o) => {
      if (o instanceof T.Mesh)
        triangles +=
          (o.geometry.index?.count ??
            o.geometry.getAttribute("position").count) / 3;
    });
    counts.push(triangles);
  }
  assert.ok(counts[0] > counts[1] && counts[1] > counts[2]);
});
test("courier can step from the mapped base ground onto the 37 cm higher road surface", () => {
  const g: WalkGround = {
    floor: (x) => (x < 1 ? -0.25 : 0.12),
    blocked: () => false,
  };
  const w = new Walker(0, 0, -0.25);
  for (let i = 0; i < 100; i++) w.step(1 / 120, { ...still, x: 1 }, g);
  assert.ok(w.x > 1);
  assert.equal(w.y, 0.12);
  assert.equal(w.grounded, true);
});
