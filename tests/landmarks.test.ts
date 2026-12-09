import { test } from "node:test";
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { kapaleeshwararGeometry } from "../src/world/landmarks/kapaleeshwarar";
import { buildSector, disposeSector } from "../src/world/rendering/sector";
import * as T from "three";
import type { SectorData } from "../src/world/types";

test("temple study stays inside the real footprint and reaches the published height", () => {
  const source: SectorData = JSON.parse(
    readFileSync("public/world/utm44-210-720.json", "utf8"),
  );
  const b = source.buildings.find((b) => b.id === "w208567697")!;
  const geometry = kapaleeshwararGeometry(b, source.origin)!;
  const p = geometry.getAttribute("position"),
    ring = b.rings[0];

  for (let n = 0; n < p.count; n++) {
    // Point-in-polygon plus 1 mm boundary tolerance handles the source's
    // nearly collinear, slightly concave vertices and Float32 storage.
    const x = p.getX(n),
      z = p.getZ(n);
    let inside = false,
      distance = Infinity;
    for (let i = 1; i < ring.length; i++) {
      const a = ring[i - 1],
        c = ring[i],
        dx = c[0] - a[0],
        dz = c[1] - a[1];
      const t = Math.max(
        0,
        Math.min(1, ((x - a[0]) * dx + (z - a[1]) * dz) / (dx * dx + dz * dz)),
      );
      distance = Math.min(
        distance,
        Math.hypot(x - a[0] - t * dx, z - a[1] - t * dz),
      );
      if (
        a[1] > z !== c[1] > z &&
        x < ((c[0] - a[0]) * (z - a[1])) / (c[1] - a[1]) + a[0]
      )
        inside = !inside;
    }
    assert.ok(
      inside || distance <= 0.001,
      `vertex outside source footprint: ${x},${z}; ${distance} m`,
    );
    assert.ok(Number.isFinite(p.getY(n)));
  }
  geometry.computeBoundingBox();
  assert.ok(Math.abs(geometry.boundingBox!.max.y - 37.3) < 0.001);
  assert.ok(Math.abs(geometry.boundingBox!.min.y - 0.3) < 0.001);
  const modelMesh = new T.Mesh(
    geometry,
    new T.MeshBasicMaterial({ side: T.DoubleSide }),
  );
  const inward = new T.Vector3(-0.948, 0, -0.318).normalize();
  const entrance = new T.Vector3(877.142, 2.3, 1042.97);
  const ray = new T.Raycaster(
    entrance.clone().addScaledVector(inward, -10),
    inward,
    0,
    40,
  );
  assert.equal(
    ray.intersectObject(modelMesh).length,
    0,
    "mapped entrance is an open passage",
  );
  ray.ray.origin.add(new T.Vector3(0.318, 0, -0.948).multiplyScalar(3));
  assert.ok(
    ray.intersectObject(modelMesh).length > 0,
    "stone pier remains beside passage",
  );
  (modelMesh.material as T.Material).dispose();
  geometry.dispose();
  const data: SectorData = {
    ...source,
    surfaces: [],
    lines: [],
    trees: [],
    buildings: [b],
    buildingParts: [],
    buildingCuts: {},
  };
  const flat = buildSector(data, true);
  assert.equal(flat.getObjectByName("landmark-studies"), undefined);
  const mesh = flat.getObjectByName("buildings") as T.Mesh;
  mesh.geometry.computeBoundingBox();
  assert.ok(Math.abs(mesh.geometry.boundingBox!.max.y - 0.3) < 0.001);
  disposeSector(flat);
  const model = buildSector(data, false);
  assert.ok(model.getObjectByName("landmark-studies"));
  assert.equal(model.getObjectByName("buildings"), undefined);
  disposeSector(model);
});

test("tagged canopy keeps its real 4 m clearance instead of blocking the road", () => {
  const source: SectorData = JSON.parse(
    readFileSync("public/world/utm44-210-720.json", "utf8"),
  );
  const roof = source.buildings.find((b) => b.id === "w1552618811")!;
  assert.equal(roof.min_height, 4);
  assert.equal(roof.height, 5);
  assert.equal(roof.min_height_source, "min_height tag");
  const root = buildSector({
    ...source,
    buildings: [roof],
    buildingParts: [],
    buildingCuts: {},
    surfaces: [],
    lines: [],
    trees: [],
  });
  const mesh = root.getObjectByName("canopies") as T.Mesh;
  assert.ok(mesh);
  assert.equal(root.getObjectByName("buildings"), undefined);
  mesh.geometry.computeBoundingBox();
  assert.ok(Math.abs(mesh.geometry.boundingBox!.min.y - 4.3) < 0.001);
  assert.ok(Math.abs(mesh.geometry.boundingBox!.max.y - 5.3) < 0.001);
  const center = mesh.geometry.boundingBox!.getCenter(new T.Vector3());
  const ray = new T.Raycaster(
    new T.Vector3(center.x, 2, center.z - 30),
    new T.Vector3(0, 0, 1),
    0,
    60,
  );
  assert.equal(ray.intersectObject(mesh).length, 0);
  ray.ray.origin.y = 4.7;
  assert.ok(ray.intersectObject(mesh).length > 0);
  disposeSector(root);
});

test("Chepauk study preserves its mapped field opening and stand footprint", () => {
  const source: SectorData = JSON.parse(
    readFileSync("public/world/utm44-210-722.json", "utf8"),
  );
  const building = source.buildings.find((b) => b.id === "r60961")!;
  const root = buildSector({
    ...source,
    buildings: [building],
    buildingParts: [],
    buildingCuts: {},
    surfaces: [],
    lines: [],
    trees: [],
  });
  const mesh = root.getObjectByName("landmark-studies") as T.Mesh;
  assert.ok(mesh);
  const p = mesh.geometry.getAttribute("position");
  const inside = (x: number, z: number, ring: number[][]) => {
    let hit = false,
      distance = Infinity;
    for (let i = 1; i < ring.length; i++) {
      const a = ring[i - 1],
        b = ring[i],
        dx = b[0] - a[0],
        dz = b[1] - a[1];
      const t = Math.max(
        0,
        Math.min(1, ((x - a[0]) * dx + (z - a[1]) * dz) / (dx * dx + dz * dz)),
      );
      distance = Math.min(
        distance,
        Math.hypot(x - a[0] - t * dx, z - a[1] - t * dz),
      );
      if (a[1] > z !== b[1] > z && x < (dx * (z - a[1])) / dz + a[0])
        hit = !hit;
    }
    return { hit, distance };
  };
  for (let i = 0; i < p.count; i++) {
    const outer = inside(p.getX(i), p.getZ(i), building.rings[0]);
    assert.ok(
      outer.hit || outer.distance <= 0.002,
      "study outside mapped outer stand boundary",
    );
    for (const ring of building.rings.slice(1)) {
      const inner = inside(p.getX(i), p.getZ(i), ring);
      assert.ok(
        !inner.hit || inner.distance <= 0.002,
        "study intrudes into mapped field",
      );
    }
  }
  const hole = building.rings[1],
    center = hole
      .slice(0, -1)
      .reduce(
        (sum, p) => [
          sum[0] + p[0] / (hole.length - 1),
          sum[1] + p[1] / (hole.length - 1),
        ],
        [0, 0],
      );
  const ray = new T.Raycaster(
    new T.Vector3(center[0], 100, center[1]),
    new T.Vector3(0, -1, 0),
    0,
    120,
  );
  assert.equal(
    ray.intersectObject(mesh).length,
    0,
    "field must remain open in actual triangles",
  );
  mesh.geometry.computeBoundingBox();
  assert.ok(mesh.geometry.boundingBox!.max.y <= 26.801);
  let disposed = false;
  mesh.geometry.addEventListener("dispose", () => {
    disposed = true;
  });
  disposeSector(root);
  assert.ok(disposed);
});

test("museum theatre arcade stays on its source footprint and is not filled by its duplicate parent", async () => {
  const { museumData, museumTheatreGeometry, museumStudyAvailable } =
    await import("../src/world/landmarks/museum");
  const source: SectorData = JSON.parse(
    readFileSync("public/world/utm44-209-722.json", "utf8"),
  );
  const theatre = source.buildings.find((b) => b.id === museumData.source_id)!;
  const geometry = museumTheatreGeometry(theatre, source.origin)!;
  assert.ok(geometry);
  const positions = geometry.getAttribute("position"),
    ring = theatre.rings[0];
  for (let i = 0; i < positions.count; i++) {
    const x = positions.getX(i),
      z = positions.getZ(i);
    let inside = false,
      distance = Infinity;
    for (let j = 1; j < ring.length; j++) {
      const a = ring[j - 1],
        b = ring[j],
        dx = b[0] - a[0],
        dz = b[1] - a[1];
      const t = Math.max(
        0,
        Math.min(1, ((x - a[0]) * dx + (z - a[1]) * dz) / (dx * dx + dz * dz)),
      );
      distance = Math.min(
        distance,
        Math.hypot(x - a[0] - t * dx, z - a[1] - t * dz),
      );
      if (a[1] > z !== b[1] > z && x < (dx * (z - a[1])) / dz + a[0])
        inside = !inside;
    }
    assert.ok(
      inside || distance <= 0.002,
      "arcade vertex outside mapped footprint",
    );
  }
  geometry.dispose();
  const root = buildSector({
    ...source,
    buildings: source.buildings.filter((b) =>
      [museumData.source_id, museumData.parent_id].includes(b.id),
    ),
    buildingParts: [],
    surfaces: [],
    lines: [],
    trees: [],
    roadMesh: [],
    terrainSurface: [],
    terrainMesh: [],
    terrainWalls: [],
  });
  root.updateMatrixWorld(true);
  for (const opening of museumData.openings) {
    const [x, z] = opening.outer,
      [dx, dz] = opening.inward;
    const ray = new T.Raycaster(
      new T.Vector3(x - dx, 2.5, z - dz),
      new T.Vector3(dx, 0, dz),
      0,
      10,
    );
    const hits = ray.intersectObject(root, true);
    assert.ok(hits.length > 0, "back wall expected behind arcade");
    assert.ok(
      hits[0].distance > 2.5,
      "duplicate parent or spandrel fills the arcade",
    );
    ray.ray.origin.y = 7.6;
    assert.ok(
      ray.intersectObject(root, true)[0].distance < 1.1,
      "cornice should bridge the opening",
    );
  }
  let disposed = 0;
  root.traverse((o) => {
    if (o instanceof T.Mesh)
      o.geometry.addEventListener("dispose", () => disposed++);
  });
  disposeSector(root);
  assert.ok(disposed >= 2);
  const changed = structuredClone(theatre);
  changed.rings[0][0][0] += 0.1;
  assert.equal(
    museumStudyAvailable(
      [changed, source.buildings.find((b) => b.id === museumData.parent_id)!],
      source.origin,
    ),
    false,
    "parent clipping must stop when the child source changes",
  );
  assert.equal(
    museumTheatreGeometry(changed, source.origin),
    null,
    "stale study must not override revised source footprint",
  );
});
