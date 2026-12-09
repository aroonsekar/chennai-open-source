import { test } from "node:test";
import assert from "node:assert/strict";
import { roadLayout } from "../src/world/roads/layout";
import { RoadSurface } from "../src/world/roads/surface";
import { buildRoadDecor } from "../src/world/roads/render";
import { WalkingGround } from "../src/walking/ground";
import { buildSector, disposeSector } from "../src/world/rendering/sector";
import type { SectorData, TriangleLayer } from "../src/world/types";
function rectangle(
  x0: number,
  x1: number,
  z0: number,
  z1: number,
  h = (x: number) => 0.12,
): TriangleLayer {
  return {
    positions: [x0, h(x0), z0, x1, h(x1), z0, x1, h(x1), z1, x0, h(x0), z1],
    indices: [0, 1, 2, 0, 2, 3],
    color: "#858b85",
  };
}
function fixture(): SectorData {
  return {
    id: "test",
    origin: [420000, 1442000],
    bounds: [420000, 1440000, 422000, 1442000],
    surfaces: [],
    buildings: [],
    trees: [],
    lines: [
      {
        kind: "roads",
        id: "way1",
        name: "Test Road",
        tags: { highway: "secondary", lanes: "2" },
        points: [
          [0, 100],
          [2000, 100],
        ],
      },
    ],
    roadMesh: [rectangle(0, 2000, 96, 104)],
    roadCatalogue: {
      version: 1,
      id: "test",
      roads: [
        {
          line: 0,
          width: 8,
          widthSource: "lanes",
          phase: 0,
          junctions: [],
          features: [],
          markings: "yes",
          sidewalk: "no",
        },
      ],
    },
  };
}
test("decorations retain source geometry, conform to sloping roads and keep source-controlled signal placement", () => {
  const d = fixture();
  d.roadMesh = [rectangle(0, 2000, 96, 104, (x) => 0.12 + x * 0.01)];
  const before = JSON.stringify(d),
    l = roadLayout(d, [100, 100], 140),
    s = new RoadSurface(d);
  assert.equal(JSON.stringify(d), before);
  assert.ok(l.stats.edgeSegments > 0 && l.stats.laneSegments > 0);
  assert.equal(l.signals.length, 0);
  for (let i = 0; i < l.paint.length; i += 3) {
    const [x, y, z] = l.paint.slice(i, i + 3);
    assert.ok(Math.abs(y - s.height(x, z, y)! - 0.018) < 1e-6);
    assert.ok(z >= 96 && z <= 104);
  }
  assert.equal(l.stats.rejectedGrade, 0);
});
test("dash phase and edge paint meet at sector boundaries", () => {
  const a = fixture(),
    b = fixture();
  b.origin[0] += 2000;
  b.roadCatalogue!.roads[0].phase = 2000;
  const left = roadLayout(a, [1000, 100], 3000),
    right = roadLayout(b, [1000, 100], 3000);
  const seam = (p: number[], x: number) =>
    p.some(
      (v, i) =>
        i % 3 === 0 && Math.abs(v - x) < 1e-8 && Math.abs(p[i + 2] - 100) < 0.1,
    );
  assert.ok(seam(left.paint, 2000));
  assert.ok(seam(right.paint, 0));
  assert.equal(left.stats.rejectedSupport, 0);
  assert.equal(right.stats.rejectedSupport, 0);
});
test("grade-separated paint chooses its own deck and never bridges unsupported road holes", () => {
  const d = fixture();
  d.roadMesh = [
    rectangle(0, 2000, 96, 104),
    rectangle(0, 2000, 96, 104, () => 5),
  ];
  d.lines[0].tags.bridge = "yes";
  const l = roadLayout(d, [100, 100], 50);
  assert.ok(l.paint.length);
  for (let i = 1; i < l.paint.length; i += 3)
    assert.ok(Math.abs(l.paint[i] - 5.018) < 1e-8);
  d.lines[0].tags.bridge = "no";
  d.roadMesh = [rectangle(0, 90, 96, 104), rectangle(110, 2000, 96, 104)];
  const hole = roadLayout(d, [100, 100], 40);
  for (let i = 0; i < hole.paint.length; i += 9) {
    const xs = [hole.paint[i], hole.paint[i + 3], hole.paint[i + 6]];
    assert.ok(Math.max(...xs) <= 90 || Math.min(...xs) >= 110);
  }
});
test("mapped signals have collision support; inferred medians occupy dry gaps and are walkable raised surfaces", () => {
  const d = fixture();
  d.lines = [
    {
      kind: "roads",
      id: "a",
      name: "Test arterial",
      tags: { highway: "secondary", oneway: "yes" },
      points: [
        [10, 40],
        [190, 40],
      ],
    },
    {
      kind: "roads",
      id: "b",
      name: "Test arterial",
      tags: { highway: "secondary", oneway: "yes" },
      points: [
        [190, 49],
        [10, 49],
      ],
    },
  ];
  d.roadMesh = [rectangle(0, 200, 37, 43), rectangle(0, 200, 46, 52)];
  d.coverage = [
    [
      [
        [0, 0],
        [2000, 0],
        [2000, 2000],
        [0, 2000],
        [0, 0],
      ],
    ],
  ];
  d.roadCatalogue!.roads = [0, 1].map((line) => ({
    line,
    width: 6,
    widthSource: "tag",
    phase: 0,
    junctions: [],
    features:
      line === 0
        ? [
            {
              id: "n1",
              kind: "traffic_signals",
              xy: [80, 40],
              station: 70,
              distance: 0,
              tags: {},
            },
          ]
        : [],
    markings: "yes",
    sidewalk: "no",
  }));
  const root = buildRoadDecor(d, [100, 45], 200),
    l = roadLayout(d, [100, 45], 200),
    s = new RoadSurface(d);
  assert.ok(l.medians.length > 0);
  assert.ok(l.signals.length > 0);
  for (const m of l.medians) assert.equal(s.height(m.x, m.z), null);
  const ground = new WalkingGround(d.origin as [number, number], [
    [
      [-1, -1],
      [2001, -1],
      [2001, 2001],
      [-1, 2001],
      [-1, -1],
    ],
  ]);
  ground.sync(["test"], new Map([["test", d]]));
  const m = l.medians[0];
  assert.ok(Math.abs(ground.floor(m.x, m.z, 0.12)! - 0.34) < 1e-8);
  const medianMesh = root.getObjectByName(
    "road-medians",
  ) as import("three").Mesh;
  medianMesh.geometry.computeBoundingBox();
  assert.ok(
    Math.abs(medianMesh.geometry.boundingBox!.max.y - 0.34) < 1e-6,
    "visible median top matches its walkable surface",
  );
  const p = l.signals[0];
  assert.equal(ground.blocked(p.x, p.z, -0.25, 0.29, 1.72), true);
  disposeSector(root);
  const distant = buildSector(d, false, true);
  assert.equal(
    d.roadDecorCollision,
    undefined,
    "unloaded furniture must not retain invisible collisions",
  );
  disposeSector(distant);
});

test("known unmarked and unpaved roads do not acquire inferred lane paint", () => {
  for (const style of ["unpaved", "unmarked"]) {
    const d = fixture();
    if (style === "unpaved") d.lines[0].tags.surface = "unpaved";
    else d.roadCatalogue!.roads[0].markings = "no";
    const l = roadLayout(d, [100, 100], 100);
    assert.equal(l.paint.length, 0);
  }
});

test("signals never occupy the wider road union at an intersection", () => {
  const d = fixture();
  d.roadMesh!.push(rectangle(76, 84, 80, 120));
  d.roadCatalogue!.roads[0].features = [
    {
      id: "junction-node",
      kind: "traffic_signals",
      xy: [80, 100],
      station: 80,
      distance: 0,
      tags: {},
    },
  ];
  const l = roadLayout(d, [80, 100], 100);
  assert.equal(
    l.signals.length,
    0,
    "omit pole when a short verge search stays in the cross street",
  );
  assert.equal(l.stats.rejectedPoleOnRoad, 2);
});
