import fs from "node:fs";
import * as T from "three";
import { buildSector, disposeSector } from "../src/world/rendering/sector";
const root = process.env.WORLD_CROSSING_DATA_ROOT ?? "data/chennai/experiments/ribbon-elevations/terrain-pilot";
const probes = JSON.parse(
  fs.readFileSync(
    process.env.WORLD_CROSSING_PROBES ?? "data/chennai/validation/ribbon-crossing-probes.json",
    "utf8",
  ),
).rows;
const rows = [];
for (const id of new Set<string>(probes.map((p: any) => p.id))) {
  const d = JSON.parse(fs.readFileSync(`${root}/${id}.json`, "utf8"));
  const mesh = buildSector({
    ...d,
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
  for (const p of probes.filter((p: any) => p.id === id)) {
    const ray = new T.Raycaster(
      new T.Vector3(p.xy[0] - d.origin[0], 100, d.origin[1] - p.xy[1]),
      new T.Vector3(0, -1, 0),
    );
    const heights = ray.intersectObject(mesh, true).map((h) => h.point.y);
    const deviations = p.heights.map((target: number) =>
      Math.min(...heights.map((h) => Math.abs(h - target))),
    );
    const matched = p.heights.map((target: number) =>
      heights.reduce(
        (best: number | undefined, h) =>
          best === undefined || Math.abs(h - target) < Math.abs(best - target)
            ? h
            : best,
        undefined,
      ),
    );
    const separation = Math.abs(matched[0] - matched[1]);
    rows.push({
      ...p,
      actual_heights: heights,
      deviations,
      separation,
      passes: deviations.every((n: number) => n <= 0.01) && separation >= 2.99,
    });
  }
  disposeSector(mesh);
}
const report = {
  samples: rows.length,
  failed: rows.filter((r) => !r.passes),
  maxDeviation: Math.max(...rows.flatMap((r) => r.deviations)),
  minimumSeparation: Math.min(...rows.map((r) => r.separation)),
  rows,
  note: "Actual rendered road-only triangle rays at source centreline crossings. 1 cm interpolation tolerance; does not certify entire deck widths, deck thickness, rails or surveyed navigation clearances.",
};
fs.writeFileSync(
  process.env.WORLD_CROSSING_REPORT ?? "data/chennai/validation/ribbon-crossing-rays.json",
  JSON.stringify(report, null, 2),
);
console.log(JSON.stringify({ ...report, rows: undefined }));
if (report.failed.length)
  throw Error("Crossing mesh/profile consistency failed");
