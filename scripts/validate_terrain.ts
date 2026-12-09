import fs from "node:fs";
import * as T from "three";
import { buildSector, disposeSector } from "../src/world/rendering/sector";
import type { SectorData } from "../src/world/types";
const dir = process.env.WORLD_TERRAIN_ROOT ?? "data/chennai/experiments/ribbon-elevations/terrain-pilot";
const validation = process.env.WORLD_TERRAIN_VALIDATION ?? "data/chennai/validation";
const probes = JSON.parse(
  fs.readFileSync(`${validation}/terrain-probes.json`, "utf8"),
);
const rows = [];
const failures = [];
for (const row of probes.rows) {
  const data: SectorData = JSON.parse(
    fs.readFileSync(`${dir}/${row.id}.json`, "utf8"),
  );
  const root = buildSector(data);
  root.updateMatrixWorld(true);
  const roadOnly = buildSector({
    ...data,
    terrainSurface: [],
    terrainMesh: [],
    terrainWalls: [],
    surfaces: [],
    buildings: [],
    buildingParts: [],
    landmarkStudies: [],
    lines: [],
    trees: [],
  });
  roadOnly.updateMatrixWorld(true);
  const road = roadOnly.getObjectByName("surfaces")!;
  const surfaces = root.getObjectByName("surfaces")!;
  let checked = 0,
    skipped = 0,
    portalChecked = 0;
  for (const [x, z] of row.cut_samples) {
    const ray = new T.Raycaster(
      new T.Vector3(x, 1000, z),
      new T.Vector3(0, -1, 0),
    );
    const expected = ray.intersectObject(road)[0];
    if (!expected || expected.point.y >= -0.251) {
      skipped++;
      continue;
    }
    const actual = ray.intersectObject(surfaces)[0];
    checked++;
    if (!actual || Math.abs(actual.point.y - expected.point.y) > 0.002)
      failures.push({
        id: row.id,
        kind: "covered approach",
        x,
        z,
        expected: expected.point.y,
        actual: actual?.point.y,
      });
  }
  const meshes: T.Object3D[] = [];
  root.traverse((o) => {
    if (o instanceof T.Mesh) meshes.push(o);
  });
  for (const p of row.portals) {
    const ray = new T.Raycaster(
      new T.Vector3(...(p.start as [number, number, number])),
      new T.Vector3(...(p.direction as [number, number, number])),
      0.001,
      p.length,
    );
    const hits = ray.intersectObjects(meshes, false);
    portalChecked++;
    if (hits.length)
      failures.push({
        id: row.id,
        kind: "portal obstruction",
        way: p.way,
        node: p.node,
        hit: hits[0].point.toArray(),
        distance: hits[0].distance,
      });
  }
  rows.push({ id: row.id, checked, skipped, portalChecked });
  disposeSector(root);
  disposeSector(roadOnly);
}
const report = {
  status: failures.length
    ? "needs investigation"
    : "ray checks passed; inferred model only",
  samples: rows.reduce((n, r) => n + r.checked, 0),
  portals: rows.reduce((n, r) => n + r.portalChecked, 0),
  failures,
  rows,
  unconnectedSourceEnds: probes.unconnected_source_ends,
  note: "Actual Three.js meshes. Downward terrain-only checks exclude building footprint conflicts; portal rays include all rendered meshes. These are model checks, not surveyed clearances.",
};
fs.writeFileSync(
  `${validation}/terrain-raychecks.json`,
  JSON.stringify(report, null, 2),
);
console.log(JSON.stringify({ ...report, rows: undefined }));
if (failures.length) throw Error("Terrain opening or portal checks failed");
