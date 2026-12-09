import fs from "node:fs";
fs.mkdirSync("data/chennai/roads", { recursive: true });
import { roadLayout } from "../../src/world/roads/layout";
import { RoadPath, RoadSurface } from "../../src/world/roads/surface";
import type { SectorData, Manifest } from "../../src/world/types";
const manifest: Manifest = JSON.parse(
  fs.readFileSync("public/world/manifest.json", "utf8"),
);
const results = [],
  sites: any[] = [];
let count = 0;
for (const sector of manifest.sectors) {
  const data: SectorData = JSON.parse(
    fs.readFileSync(`public/world/${sector.id}.json`, "utf8"),
  );
  data.roadCatalogue = JSON.parse(
    fs.readFileSync(`public/world/road-details/${sector.id}.json`, "utf8"),
  );
  const t = performance.now(),
    layout = roadLayout(data, [1000, 1000], 1500),
    surface = new RoadSurface(data);
  let invalid = 0,
    maxLift = 0;
  for (const positions of [layout.paint, layout.wear])
    for (let i = 0; i < positions.length; i += 3) {
      const [x, y, z] = positions.slice(i, i + 3),
        h = surface.height(x, z, y);
      if (!Number.isFinite(x + y + z) || h === null) invalid++;
      else maxLift = Math.max(maxLift, Math.abs(y - h));
    }
  const polesOnRoad = layout.signals.filter(
    (p) => surface.height(p.x, p.z) !== null,
  ).length;
  results.push({
    id: sector.id,
    ...layout.stats,
    paintTriangles: layout.paint.length / 9,
    wearTriangles: layout.wear.length / 9,
    invalidVertices: invalid,
    polesOnRoad,
    maxVertexLiftMetres: maxLift,
    generationMs: performance.now() - t,
  });
  const inside =
    sector.origin[0] > 410000 &&
    sector.origin[0] < 424000 &&
    sector.origin[1] > 1438000 &&
    sector.origin[1] < 1448000;
  if (inside) {
    for (const type of ["signals", "medians", "wear"] as const)
      if (layout[type].length) {
        const p =
          type === "wear"
            ? { x: layout.wear[0], z: layout.wear[2] }
            : layout[type][0];
        const near = data.lines
          .filter((l) => l.kind === "roads")
          .map((l) => ({ l, hit: new RoadPath(l.points).closest(p.x, p.z) }))
          .sort((a, b) => a.hit.distance - b.hit.distance)[0];
        const hit = near.hit,
          d = Math.max(0.01, hit.distance),
          nx = (hit.x - p.x) / d,
          nz = (hit.z - p.z) / d;
        const camera = [hit.tx * 17 + nx * 5, 8, hit.tz * 17 + nz * 5];
        const closeCamera = [hit.tx * 6 + nx * 2, 3.2, hit.tz * 6 + nz * 2];
        sites.push({
          id: `${sector.id}-${type}`,
          kind: type,
          sector: sector.id,
          xy: [sector.origin[0] + p.x, sector.origin[1] - p.z],
          local: [p.x, p.z],
          name: `${near.l.name || near.l.tags.highway + " road"} · ${type === "signals" ? "signals" : type === "medians" ? "divider" : "surface wear"}`,
          camera,
          closeCamera,
          stats: layout.stats,
        });
      }
  }
  if (++count % 30 === 0) console.log("ROAD AUDIT", count, results.at(-1));
}
const sum = (k: string) =>
  results.reduce((n, r) => n + Number((r as any)[k] || 0), 0);
const totals = Object.fromEntries(
  Object.keys(results[0])
    .filter((k) => k !== "id")
    .map((k) => [k, sum(k)]),
);
totals.maxVertexLiftMetres = Math.max(
  ...results.map((r) => r.maxVertexLiftMetres),
);
fs.writeFileSync(
  "data/chennai/roads/layout-report.json",
  JSON.stringify(
    {
      method:
        "Full tile layout generation in all retained runtime cells. Paint/wear vertex support checked against accepted triangles; source geometry unchanged. Inferred details are not surveyed road furniture. Radius was 1500m for audit; runtime near detail capped at 360m.",
      totals,
      sectors: results,
    },
    null,
    2,
  ),
);
fs.writeFileSync(
  "public/world/road-details/sites.json",
  JSON.stringify(sites, null, 2),
);
console.log("TOTALS", totals, "SITES", sites.length);
if (
  sum("invalidVertices") ||
  sum("polesOnRoad") ||
  totals.maxVertexLiftMetres > 0.022
)
  process.exitCode = 1;
