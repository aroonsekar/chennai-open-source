import { test } from "node:test";
import assert from "node:assert/strict";
import { rebaseOrigin } from "../src/world/geo/origin";
import { Streamer } from "../src/world/streaming/streamer";
import { distanceToBounds, footprintNear } from "../src/world/geo/lod";
import { project, unproject } from "../src/world/geo/projection";
import { buildSector, disposeSector } from "../src/world/rendering/sector";
import * as T from "three";
import type { SectorData } from "../src/world/types";
test("UTM projection preserves metre scale and geographic round-trip", () => {
  for (const p of [
    [80.275, 13.082],
    [80.282, 13.052],
    [80.225, 13.008],
  ]) {
    const xy = project(p[0], p[1]);
    assert.ok(xy[0] > 400000 && xy[0] < 450000);
    assert.ok(xy[1] > 1400000 && xy[1] < 1500000);
    const ll = unproject(xy[0], xy[1]);
    assert.ok(Math.abs(ll[0] - p[0]) < 1e-7 && Math.abs(ll[1] - p[1]) < 1e-7);
  }
  const a = project(80.275, 13),
    b = project(80.275, 13.001);
  assert.ok(
    Math.hypot(a[0] - b[0], a[1] - b[1]) > 110 &&
      Math.hypot(a[0] - b[0], a[1] - b[1]) < 112,
  );
});
test("footprint triangulation retains courtyard holes and north-up local geometry", () => {
  const sector: SectorData = {
    id: "test",
    origin: [0, 0],
    bounds: [0, 0, 2000, 2000],
    surfaces: [],
    lines: [],
    trees: [],
    buildings: [
      {
        id: "w1",
        height: 12,
        height_source: "inferred",
        color_index: 0,
        rings: [
          [
            [10, 20],
            [110, 20],
            [110, 120],
            [10, 120],
            [10, 20],
          ],
          [
            [40, 50],
            [40, 90],
            [80, 90],
            [80, 50],
            [40, 50],
          ],
        ],
      },
    ],
  };
  const root = buildSector(sector, true);
  const mesh = root.getObjectByName("buildings") as T.Mesh;
  const p = (
    mesh.geometry.index ? mesh.geometry.toNonIndexed() : mesh.geometry
  ).getAttribute("position");
  let area = 0;
  for (let i = 0; i < p.count; i += 3) {
    const ax = p.getX(i),
      az = p.getZ(i),
      bx = p.getX(i + 1),
      bz = p.getZ(i + 1),
      cx = p.getX(i + 2),
      cz = p.getZ(i + 2);
    area += Math.abs((bx - ax) * (cz - az) - (cx - ax) * (bz - az)) / 2;
    assert.ok(p.getZ(i) >= 20 && p.getZ(i) <= 120);
  }
  assert.ok(Math.abs(area - 8400) < 0.01);
  let disposed = false;
  mesh.geometry.addEventListener("dispose", () => (disposed = true));
  disposeSector(root);
  assert.ok(disposed);
});

test("mapped building parts replace covered outline volume and respect minimum height", () => {
  const ring = [
    [10, 10],
    [20, 10],
    [20, 20],
    [10, 20],
    [10, 10],
  ];
  const base = {
    id: "outline",
    rings: [ring],
    height: 45,
    height_source: "tag",
    color_index: 0,
  };
  const sector: SectorData = {
    id: "parts",
    origin: [0, 0],
    bounds: [0, 0, 2000, 2000],
    surfaces: [],
    lines: [],
    trees: [],
    buildings: [base],
    buildingCuts: { "0": [] },
    buildingParts: [{ ...base, id: "part", height: 15, min_height: 5 }],
  };
  const root = buildSector(sector);
  const geometry = (root.getObjectByName("buildings") as T.Mesh).geometry;
  geometry.computeBoundingBox();
  assert.ok(Math.abs(geometry.boundingBox!.max.y - 15.3) < 0.001);
  assert.ok(Math.abs(geometry.boundingBox!.min.y - 5.3) < 0.001);
  disposeSector(root);
  const flat = buildSector(sector, true);
  const positions = (
    flat.getObjectByName("buildings") as T.Mesh
  ).geometry.getAttribute("position");
  assert.ok(positions.count > 0);
  for (let i = 0; i < positions.count; i++)
    assert.ok(Math.abs(positions.getY(i) - 0.3) < 0.001);
  disposeSector(flat);
});

test("detail follows nearby footprints even at a sector corner", () => {
  assert.equal(distanceToBounds(1990, 1990, [0, 0, 2000, 2000]), 0);
  const near = [
    [1980, 1980],
    [1990, 1980],
    [1990, 1990],
    [1980, 1990],
  ];
  assert.ok(footprintNear(near, [1995, 1995], 900));
  assert.equal(
    footprintNear(
      [
        [0, 0],
        [10, 0],
        [10, 10],
      ],
      [1995, 1995],
      900,
    ),
    false,
  );
});

test("road surface vertices use continuous profiles while validation stays flat", () => {
  const sector: SectorData = {
    id: "ramp",
    origin: [0, 0],
    bounds: [0, 0, 2000, 2000],
    buildings: [],
    lines: [],
    trees: [],
    surfaces: [
      {
        kind: "roads",
        rings: [
          [
            [10, 10],
            [20, 10],
            [20, 110],
            [10, 110],
            [10, 10],
          ],
        ],
        height: 0.12,
        color: "#858b85",
        elevations: [[5.12, 5.12, 0.12, 0.12, 5.12]],
      },
    ],
  };
  for (const flat of [false, true]) {
    const root = buildSector(sector, flat);
    const mesh = root.getObjectByName("surfaces") as T.Mesh;
    const p = (
      mesh.geometry.index ? mesh.geometry.toNonIndexed() : mesh.geometry
    ).getAttribute("position");
    for (let i = 0; i < p.count; i++) {
      if (p.getX(i) < 9 || p.getX(i) > 21) continue;
      const expected = flat ? 0.12 : p.getZ(i) < 50 ? 5.12 : 0.12;
      assert.ok(Math.abs(p.getY(i) - expected) < 0.0001);
    }
    disposeSector(root);
  }
});

test("a cleared in-flight sector cannot attach a stale duplicate mesh", async () => {
  const data: SectorData = {
    id: "test",
    origin: [0, 2000],
    bounds: [0, 0, 2000, 2000],
    surfaces: [],
    buildings: [],
    lines: [],
    trees: [],
  };
  const info = {
    id: "test",
    origin: [0, 2000],
    bounds: [0, 0, 2000, 2000],
    bbox: [0, 0, 1, 1],
    bytes: 100,
    buildings: 0,
    status: "test",
    area_km2: 4,
  };
  const scene = new T.Scene(),
    stream = new Streamer(scene, {
      sectors: [info],
      landmarks: [],
      default: [0, 0],
      master_status: "test",
      projection_controls: [],
    });
  const previousFetch = globalThis.fetch;
  let release!: (value: SectorData) => void;
  const delayed = new Promise<SectorData>((resolve) => {
    release = resolve;
  });
  let calls = 0;
  globalThis.fetch = (async () => ({
    ok: true,
    json: () => (++calls === 1 ? delayed : Promise.resolve(data)),
  })) as typeof fetch;
  try {
    stream.wanted.add("test");
    const stale = stream.load(info);
    await Promise.resolve();
    stream.clear();
    const current = stream.load(info);
    await current;
    release(data);
    await stale;
    assert.equal(stream.loaded.size, 1);
    assert.equal(scene.children.length, 1);
    stream.clear();
    assert.equal(scene.children.length, 0);
  } finally {
    globalThis.fetch = previousFetch;
  }
});

test("3D coverage ends at the source polygon while flat maps retain matched square bounds", () => {
  const data: SectorData = {
    id: "edge",
    origin: [0, 2000],
    bounds: [0, 0, 2000, 2000],
    surfaces: [],
    buildings: [],
    lines: [],
    trees: [],
    coverage: [
      [
        [
          [0, 0],
          [1000, 0],
          [1000, 2000],
          [0, 2000],
          [0, 0],
        ],
      ],
    ],
  };
  for (const flat of [false, true]) {
    const root = buildSector(data, flat),
      mesh = root.getObjectByName("surfaces") as T.Mesh;
    const p = (
      mesh.geometry.index ? mesh.geometry.toNonIndexed() : mesh.geometry
    ).getAttribute("position");
    let area = 0;
    for (let i = 0; i < p.count; i += 3) {
      area +=
        Math.abs(
          (p.getX(i + 1) - p.getX(i)) * (p.getZ(i + 2) - p.getZ(i)) -
            (p.getX(i + 2) - p.getX(i)) * (p.getZ(i + 1) - p.getZ(i)),
        ) / 2;
      assert.ok(p.getX(i) <= (flat ? 2000 : 1000));
    }
    assert.ok(Math.abs(area - (flat ? 4000000 : 2000000)) < 0.01);
    disposeSector(root);
  }
});

test("origin rebasing preserves geographic camera and focus across long travel", () => {
  const anchor = [421000, 1445000],
    camera = new T.Vector3(5500, 850, -4200),
    target = new T.Vector3(4900, 0, -5000);
  const beforeCamera = [anchor[0] + camera.x, anchor[1] - camera.z],
    beforeFocus = [anchor[0] + target.x, anchor[1] - target.z],
    direction = target.clone().sub(camera);
  const result = rebaseOrigin(anchor, camera, target)!;
  assert.ok(result);
  assert.deepEqual(
    [result.anchor[0] + camera.x, result.anchor[1] - camera.z],
    beforeCamera,
  );
  assert.deepEqual(
    [result.anchor[0] + target.x, result.anchor[1] - target.z],
    beforeFocus,
  );
  assert.ok(target.clone().sub(camera).distanceTo(direction) < 0.000001);
  assert.equal(result.drift, 0);
  assert.equal(rebaseOrigin(result.anchor, camera, target), null);
});

test("a fetched tile is geographically placed before adjacent loads finish", async () => {
  const data: SectorData = {
    id: "early",
    origin: [422000, 1446000],
    bounds: [422000, 1444000, 424000, 1446000],
    surfaces: [],
    buildings: [],
    lines: [],
    trees: [],
  };
  const info = {
    id: data.id,
    origin: data.origin,
    bounds: data.bounds,
    bbox: [0, 0, 1, 1],
    bytes: 100,
    buildings: 0,
    status: "test",
    area_km2: 4,
  };
  const scene = new T.Scene(),
    stream = new Streamer(scene, {
      sectors: [info],
      landmarks: [],
      default: [0, 0],
      master_status: "test",
      projection_controls: [],
    });
  stream.anchor = [421100, 1445100];
  stream.wanted.add("early");
  const previous = globalThis.fetch;
  globalThis.fetch = (async () => ({
    ok: true,
    json: async () => data,
  })) as typeof fetch;
  try {
    await stream.load(info);
    assert.deepEqual(scene.children[0].position.toArray(), [900, 0, -900]);
    stream.clear();
  } finally {
    globalThis.fetch = previous;
  }
});

test("experimental road triangles preserve slopes while reference mode flattens their actual XY", () => {
  const sector: SectorData = {
    id: "ribbon",
    origin: [0, 0],
    bounds: [0, 0, 2000, 2000],
    buildings: [],
    lines: [],
    trees: [],
    surfaces: [
      {
        kind: "roads",
        height: 0.12,
        color: "#858b85",
        rings: [
          [
            [0, 0],
            [100, 0],
            [100, 100],
            [0, 100],
            [0, 0],
          ],
        ],
      },
    ],
    roadMesh: [
      {
        color: "#858b85",
        positions: [
          0, 5, 0, 100, 7, 0, 0, 5, 100, 100, 7, 0, 100, 7, 100, 0, 5, 100,
        ],
      },
    ],
  };
  const ray = new T.Raycaster(
    new T.Vector3(25, 100, 25),
    new T.Vector3(0, -1, 0),
  );
  for (const [validation, expected] of [
    [false, 5.5],
    [true, 0.12],
  ] as const) {
    const root = buildSector(sector, validation);
    root.updateMatrixWorld(true);
    const hits = ray.intersectObject(root, true);
    assert.ok(hits.length > 0);
    assert.ok(Math.abs(hits[0].point.y - expected) < 1e-5);
    disposeSector(root);
  }
});

test("reference rendering exposes missing reconstructed road geometry", () => {
  const sector: SectorData = {
    id: "missing-road",
    origin: [0, 0],
    bounds: [0, 0, 2000, 2000],
    buildings: [],
    lines: [],
    trees: [],
    surfaces: [
      {
        kind: "roads",
        height: 0.12,
        color: "#858b85",
        rings: [
          [
            [0, 0],
            [100, 0],
            [100, 100],
            [0, 100],
            [0, 0],
          ],
        ],
      },
    ],
    roadMesh: [
      {
        color: "#858b85",
        positions: [
          0, 5, 0, 50, 5, 0, 0, 5, 100, 50, 5, 0, 50, 5, 100, 0, 5, 100,
        ],
      },
    ],
  };
  const root = buildSector(sector, true);
  root.updateMatrixWorld(true);
  const ray = new T.Raycaster(
    new T.Vector3(75, 100, 25),
    new T.Vector3(0, -1, 0),
  );
  assert.ok(Math.abs(ray.intersectObject(root, true)[0].point.y + 0.25) < 1e-5);
  disposeSector(root);
});

test("indexed road transport preserves rendered positions, normals and colors", () => {
  const base: SectorData = {
    id: "indexed",
    origin: [0, 0],
    bounds: [0, 0, 2000, 2000],
    surfaces: [],
    buildings: [],
    lines: [],
    trees: [],
  };
  const vertices = [10, 1, 10, 30, 1, 10, 10, 2, 30, 30, 3, 30];
  const indices = [0, 1, 2, 1, 3, 2];
  const expanded = indices.flatMap((i) => vertices.slice(i * 3, i * 3 + 3));
  for (const validation of [false, true]) {
    const raw = buildSector(
      { ...base, roadMesh: [{ positions: expanded, color: "#858b85" }] },
      validation,
    );
    const packed = buildSector(
      {
        ...base,
        roadMesh: [{ positions: vertices, indices, color: "#858b85" }],
      },
      validation,
    );
    const a = (raw.getObjectByName("surfaces") as T.Mesh).geometry;
    const b = (packed.getObjectByName("surfaces") as T.Mesh).geometry;
    for (const name of ["position", "normal", "color"])
      assert.deepEqual(a.getAttribute(name).array, b.getAttribute(name).array);
    disposeSector(raw);
    disposeSector(packed);
  }
  assert.throws(
    () =>
      buildSector({
        ...base,
        roadMesh: [
          { positions: vertices, indices: [0, 1, 999], color: "#858b85" },
        ],
      }),
    /Invalid triangle layer/,
  );
});

test("terrain approach opening exposes the road while retaining the covered tunnel", async () => {
  const { readFileSync } = await import("node:fs");
  const data: SectorData = JSON.parse(
    readFileSync("tests/fixtures/terrain-approach.json", "utf8"),
  );
  const root = buildSector(data);
  root.updateMatrixWorld(true);
  const down = (x: number, z: number) =>
    new T.Raycaster(
      new T.Vector3(x, 100, z),
      new T.Vector3(0, -1, 0),
    ).intersectObject(root, true)[0].point.y;
  assert.ok(Math.abs(down(150, 105) + 1.88) < 0.001); // Open approach: asphalt, not grass/ground.
  assert.ok(Math.abs(down(190, 105) - 0.02) < 0.001); // Source-covered tunnel retains surface above.
  const portal = new T.Raycaster(
    new T.Vector3(170, -1, 105),
    new T.Vector3(1, 0, 0),
    0,
    30,
  );
  assert.equal(portal.intersectObject(root, true).length, 0);
  disposeSector(root);
});

test("constrained ground triangles preserve the actual narrow boundary notch", async () => {
  const { readFileSync } = await import("node:fs");
  const data: SectorData = JSON.parse(
    readFileSync("tests/fixtures/terrain-notch.json", "utf8"),
  );
  const root = buildSector(data);
  root.updateMatrixWorld(true);
  const down = (x: number, z: number) =>
    new T.Raycaster(
      new T.Vector3(x, 10, z),
      new T.Vector3(0, -1, 0),
    ).intersectObject(root, true);
  assert.equal(down(1645.2516161261638, 51.124).length, 0);
  assert.ok(Math.abs(down(1800, 1000)[0].point.y + 0.25) < 0.001);
  disposeSector(root);
});
