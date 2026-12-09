import fs from "node:fs";
import * as T from "three";
import { buildSector, disposeSector } from "../src/world/rendering/sector";
const root = process.env.WORLD_EXTENSION_ROOT ?? "data/chennai/experiments/south-01";
const probes = JSON.parse(
  fs.readFileSync(`${root}/validation/extension-profile-probes.json`, "utf8"),
);
const rows = [];
for (const id of new Set<string>(probes.rows.map((p: any) => p.id))) {
  const data = JSON.parse(
    fs.readFileSync(
      `${root}/ribbon-elevations/terrain-pilot/${id}.json`,
      "utf8",
    ),
  );
  const mesh = buildSector({
    ...data,
    coverage: [],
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
  mesh.updateMatrixWorld(true);
  for (const p of probes.rows.filter((p: any) => p.id === id)) {
    const ray = new T.Raycaster(
      new T.Vector3(p.xy[0] - data.origin[0], 100, data.origin[1] - p.xy[1]),
      new T.Vector3(0, -1, 0),
    );
    const heights = ray.intersectObject(mesh, true).map((h) => h.point.y);
    const actual = heights.reduce<number | undefined>(
      (best, h) =>
        best === undefined || Math.abs(h - p.height) < Math.abs(best - p.height)
          ? h
          : best,
      undefined,
    );
    const deviation = actual === undefined ? null : Math.abs(actual - p.height);
    const boundPass =
      actual !== undefined &&
      (p.structure_bound_m > 0
        ? actual >= p.structure_bound_m + 0.12 - 0.001
        : p.structure_bound_m < 0
          ? actual <= p.structure_bound_m + 0.12 + 0.001
          : true);
    rows.push({
      ...p,
      actual_height: actual ?? null,
      deviation_m: deviation,
      passes: deviation !== null && deviation <= 0.01 && boundPass,
    });
  }
  disposeSector(mesh);
}
const report = {
  samples: rows.length,
  affected_source_ways: probes.affected_source_ways,
  tagged_source_ways: probes.tagged_source_ways,
  failed: rows.filter((r) => !r.passes),
  max_deviation_m: Math.max(...rows.map((r) => r.deviation_m ?? Infinity)),
  rows,
  method:
    "Actual Three.js road-only triangle ray casts against independently sampled solved profiles, 1cm interpolation tolerance plus tagged minimum bounds. Does not certify entire deck widths, thickness, rail clearance or surveyed elevations.",
};
fs.writeFileSync(
  `${root}/validation/extension-profile-rays.json`,
  JSON.stringify(report, null, 2),
);
console.log(
  JSON.stringify({
    ...report,
    rows: undefined,
    failed: report.failed.slice(0, 5),
  }),
);
if (report.failed.length)
  throw Error(`Profile ray failures: ${report.failed.length}`);
