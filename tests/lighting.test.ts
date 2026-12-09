import { test } from "node:test";
import assert from "node:assert/strict";
import * as T from "three";
import { snapShadowCoordinate } from "../src/world/rendering/lighting";
import {
  buildSector,
  disposeSector,
  shared,
} from "../src/world/rendering/sector";
import type { SectorData } from "../src/world/types";
test("shadow sampling remains anchored to geographic coordinates after origin rebasing", () => {
  const world = [421512.37, 1446503.19],
    anchor = [421000, 1446000],
    next = [425321.7, 1448113.9],
    texel = 300 / 1024;
  const originalLocal = world.map((v, i) => v - anchor[i]),
    rebasedLocal = world.map((v, i) => v - next[i]);
  for (let i = 0; i < 2; i++)
    assert.equal(
      snapShadowCoordinate(anchor[i] + originalLocal[i], texel),
      snapShadowCoordinate(next[i] + rebasedLocal[i], texel),
    );
  assert.ok(
    Math.abs(snapShadowCoordinate(world[0], texel) - world[0]) <= texel / 2,
  );
});
test("shadow presets separate road casters without adding ground casters or changing source-mode materials", () => {
  const data: SectorData = {
    id: "shadow-fixture",
    origin: [0, 2000],
    bounds: [0, 0, 2000, 2000],
    coverage: [
      [
        [
          [0, 0],
          [2000, 0],
          [2000, 2000],
          [0, 2000],
          [0, 0],
        ],
      ],
    ],
    buildings: [],
    lines: [],
    trees: [],
    surfaces: [],
    roadMesh: [
      { positions: [10, 5, 10, 10, 5, 20, 20, 5, 10], color: "#858b85" },
    ],
  };
  const low = buildSector(data),
    medium = buildSector(data, false, false, undefined, true),
    flat = buildSector(data, true, false, undefined, true);
  assert.ok(low.getObjectByName("road-surfaces"));
  assert.equal(
    (low.getObjectByName("road-surfaces") as T.Mesh).castShadow,
    false,
  );
  const roads = medium.getObjectByName("road-surfaces") as T.Mesh,
    ground = medium.getObjectByName("surfaces") as T.Mesh;
  assert.ok(roads.castShadow && roads.receiveShadow);
  assert.equal(ground.castShadow, false);
  assert.equal(ground.receiveShadow, true);
  assert.deepEqual(
    Array.from(roads.geometry.getAttribute("position").array),
    data.roadMesh![0].positions,
  );
  assert.equal(flat.getObjectByName("road-surfaces"), undefined);
  assert.equal((flat.getObjectByName("surfaces") as T.Mesh).castShadow, false);
  assert.equal(shared.flat.toneMapped, false);
  for (const root of [low, medium, flat]) disposeSector(root);
});

test("downward imported road triangles are oriented upward without moving their vertices", () => {
  const data = {
    id: "winding",
    origin: [0, 0],
    bounds: [0, 0, 1, 1],
    surfaces: [],
    buildings: [],
    lines: [],
    trees: [],
    roadMesh: [
      { positions: [10, 5, 10, 20, 5, 10, 10, 5, 20], color: "#858b85" },
    ],
  } as SectorData;
  const root = buildSector(data, false, false, undefined, true);
  const mesh = root.getObjectByName("road-surfaces") as T.Mesh;
  const p = mesh.geometry.getAttribute("position"),
    n = mesh.geometry.getAttribute("normal");
  const vertices = (a: number[]) =>
    [a.slice(0, 3), a.slice(3, 6), a.slice(6, 9)]
      .map((v) => v.join(","))
      .sort();
  assert.deepEqual(
    vertices(Array.from(p.array)),
    vertices(data.roadMesh![0].positions),
  );
  for (let i = 0; i < n.count; i++) assert.equal(n.getY(i), 1);
  disposeSector(root);
});
