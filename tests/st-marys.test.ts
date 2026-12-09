import { test } from "node:test";
import assert from "node:assert/strict";
import fs from "node:fs";
import * as T from "three";
import { stMarysData, stMarysGeometry } from "../src/world/landmarks/st-marys";
import { buildSector, disposeSector } from "../src/world/rendering/sector";
import type { SectorData } from "../src/world/types";
const data = JSON.parse(
  fs.readFileSync("public/world/utm44-211-722.json", "utf8"),
) as SectorData;
const source = data.buildings.find((b) => b.id === stMarysData.source_id)!;
test("St Mary’s western tower remains taller than the nave after batching; changed sources fail closed", () => {
  const g = stMarysGeometry(source, data.origin)!;
  assert.ok(g);
  assert.equal(
    stMarysGeometry(source, [data.origin[0] + 1, data.origin[1]]),
    null,
  );
  const changed = structuredClone(source);
  changed.rings[0][0][0] += 0.01;
  assert.equal(stMarysGeometry(changed, data.origin), null);
  assert.equal(
    stMarysGeometry({ ...source, id: "unrelated" }, data.origin),
    null,
  );
  const material = new T.MeshBasicMaterial({ side: T.DoubleSide }),
    mesh = new T.Mesh(g, material);
  mesh.updateMatrixWorld();
  const height = (p: number[]) =>
    new T.Raycaster(
      new T.Vector3(p[0], 80, p[1]),
      new T.Vector3(0, -1, 0),
    ).intersectObject(mesh)[0]?.point.y;
  assert.ok(stMarysData.tower_center[0] < stMarysData.nave_center[0]);
  assert.ok(Math.abs(height(stMarysData.tower_center) - 32.1) < 0.002);
  assert.ok(
    height(stMarysData.nave_center) > 8 && height(stMarysData.nave_center) < 10,
  );
  for (const x of g.getAttribute("position").array)
    assert.ok(Number.isFinite(x));
  assert.ok(g.getAttribute("position").count / 3 < 10000);
  g.dispose();
  material.dispose();
});
test("church detail does not change source-map geometry or distant roof LOD", () => {
  const isolate = {
    ...data,
    buildings: [source],
    buildingParts: [],
    landmarkStudies: [],
    surfaces: [],
    lines: [],
    trees: [],
    roadMesh: [],
    terrainSurface: [],
    terrainMesh: [],
    terrainWalls: [],
  };
  const detailed = buildSector(isolate),
    flat = buildSector(isolate, true),
    far = buildSector(isolate, false, true);
  assert.ok(detailed.getObjectByName("landmark-studies"));
  assert.equal(flat.getObjectByName("landmark-studies"), undefined);
  assert.equal(far.getObjectByName("landmark-studies"), undefined);
  const changed = structuredClone(isolate);
  changed.buildings[0].rings[0][0][0] += 0.01;
  const fallback = buildSector(changed);
  assert.equal(fallback.getObjectByName("landmark-studies"), undefined);
  assert.ok(fallback.getObjectByName("buildings"));
  for (const root of [detailed, flat, far, fallback]) disposeSector(root);
});
