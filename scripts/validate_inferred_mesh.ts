import fs from "node:fs";
import {
  inferredGeometry,
  type InferredSector,
} from "../src/world/inferred/geometry";
const base = "public/world/inferred/south-01";
const manifest = JSON.parse(fs.readFileSync(`${base}/manifest.json`, "utf8"));
const rows = [];
let vertices = 0,
  nonfinite = 0;
for (const sector of Object.keys(manifest.sectors)) {
  const data: InferredSector = JSON.parse(
    fs.readFileSync(`${base}/${sector}.json`, "utf8"),
  );
  for (const b of data.buildings) {
    const modes = [];
    for (const roofOnly of [false, true]) {
      const g = inferredGeometry(b, roofOnly),
        p = g.getAttribute("position");
      vertices += p.count;
      for (let i = 0; i < p.count; i++)
        if (![p.getX(i), p.getY(i), p.getZ(i)].every(Number.isFinite))
          nonfinite++;
      const triangles = [];
      const n = g.index?.count ?? p.count;
      for (let i = 0; i < n; i += 3) {
        const ids = [0, 1, 2].map((j) =>
          g.index ? g.index.getX(i + j) : i + j,
        );
        if (ids.every((j) => Math.abs(p.getY(j) - (b.height + 0.3)) < 0.0001))
          triangles.push(ids.map((j) => [p.getX(j), p.getZ(j)]));
      }
      modes.push({ roofOnly, triangles });
      g.dispose();
    }
    rows.push({ sector, id: b.id, origin: data.origin, modes });
  }
}
if (nonfinite) throw Error("Nonfinite inferred vertices");
fs.writeFileSync(
  "data/chennai/validation/inferred-south-01/actual-mesh.json",
  JSON.stringify({ vertices, nonfinite, rows }),
);
console.log({
  sectors: Object.keys(manifest.sectors).length,
  fragments: rows.length,
  vertices,
  nonfinite,
});
