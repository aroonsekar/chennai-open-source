import { test } from "node:test";
import assert from "node:assert/strict";
import fs from "node:fs";
import * as T from "three";
import { senateData, senateGeometry } from "../src/world/landmarks/senate";
import { buildSector, disposeSector } from "../src/world/rendering/sector";
import type { SectorData } from "../src/world/types";
const data = JSON.parse(
    fs.readFileSync("public/world/utm44-211-722.json", "utf8"),
  ) as SectorData,
  source = data.buildings.find((b) => b.id === senateData.source_id)!;
test("Senate silhouette stays inside its source rectangle and is removed if the source changes", () => {
  const g = senateGeometry(source, data.origin)!;
  assert.ok(g);
  const p = g.getAttribute("position"),
    u = senateData.axes[0],
    v = senateData.axes[1],
    o = source.rings[0][0];
  let maxY = 0;
  // Solve the actual two source axes, rather than assuming perfect perpendicularity.
  const det = u[0] * v[1] - u[1] * v[0];
  for (let i = 0; i < p.count; i++) {
    const x = p.getX(i) - o[0],
      z = p.getZ(i) - o[1],
      a = (x * v[1] - z * v[0]) / det,
      b = (u[0] * z - u[1] * x) / det;
    assert.ok(a >= -0.002 && a <= senateData.width + 0.002);
    assert.ok(b >= -0.002 && b <= senateData.length + 0.002);
    assert.ok(Number.isFinite(p.getY(i)));
    maxY = Math.max(maxY, p.getY(i));
  }
  assert.ok(Math.abs(maxY - 31.3) < 0.001);
  assert.ok(p.count / 3 < 10000);
  assert.equal(
    senateGeometry(source, [data.origin[0] + 1, data.origin[1]]),
    null,
  );
  const changed = structuredClone(source);
  changed.rings[0][0][0] += 0.01;
  assert.equal(senateGeometry(changed, data.origin), null);
  const material = new T.MeshBasicMaterial({ side: T.DoubleSide }),
    mesh = new T.Mesh(g, material);
  mesh.updateMatrixWorld();
  // Four domes must survive batching above the main hall, not collapse to a roof plane.
  for (const a of [4.1, senateData.width - 4.1])
    for (const b of [25, senateData.length - 25]) {
      const ray = new T.Raycaster(
        new T.Vector3(
          o[0] + u[0] * a + v[0] * b,
          60,
          o[1] + u[1] * a + v[1] * b,
        ),
        new T.Vector3(0, -1, 0),
      );
      const hit = ray.intersectObject(mesh);
      assert.ok(hit.length && hit[0].point.y > 29);
    }
  let disposed = false;
  g.addEventListener("dispose", () => (disposed = true));
  g.dispose();
  assert.ok(disposed);
  material.dispose();
});
test("Senate study is detailed only near its footprint; reference maps and distant LOD retain source geometry", () => {
  const isolate = {
    ...data,
    buildings: [source],
    buildingParts: [],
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
    distant = buildSector(isolate, false, true);
  assert.ok(detailed.getObjectByName("landmark-studies"));
  assert.equal(flat.getObjectByName("landmark-studies"), undefined);
  assert.equal(distant.getObjectByName("landmark-studies"), undefined);
  assert.ok(
    (distant.getObjectByName("buildings") as T.Mesh).geometry.getAttribute(
      "position",
    ).count < 20,
  );
  for (const root of [detailed, flat, distant]) disposeSector(root);
});

test("indexed architectural transport preserves actual positions and faceted normals", async () => {
  const { studyGeometry } = await import("../src/world/landmarks/study");
  const expanded = structuredClone(
    senateData.study,
  ) as import("../src/world/types").LandmarkStudy;
  for (const part of expanded.parts)
    if (part.indices) {
      part.triangles = part.indices.map((i) => part.triangles![i]);
      delete part.indices;
    }
  const indexed = studyGeometry(senateData.study),
    plain = studyGeometry(expanded);
  for (const name of ["position", "normal", "color"])
    assert.deepEqual(
      indexed.getAttribute(name).array,
      plain.getAttribute(name).array,
    );
  indexed.dispose();
  plain.dispose();
});
