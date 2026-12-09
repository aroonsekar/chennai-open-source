import fs from "node:fs";
import * as T from "three";
import { createHash } from "node:crypto";
import { performance } from "node:perf_hooks";
import { buildSector, disposeSector } from "../src/world/rendering/sector";
const out = "data/chennai/validation/render-cost-01/exact-index";
fs.mkdirSync(out, { recursive: true });
const manifest = JSON.parse(
    fs.readFileSync("public/world/manifest.json", "utf8"),
  ),
  rows = [];
function fingerprint(root: T.Group) {
  const hash = createHash("sha256");
  let bytes = 0,
    vertices = 0,
    triangles = 0,
    indexedMeshes = 0;
  root.traverse((o) => {
    if (!(o instanceof T.Mesh) || o instanceof T.InstancedMesh) return;
    hash.update(o.name);
    const g = o.geometry;
    vertices += g.getAttribute("position").count;
    triangles += (g.index?.count ?? g.getAttribute("position").count) / 3;
    if (g.index) {
      bytes += g.index.array.byteLength;
      indexedMeshes++;
    }
    for (const [name, a] of Object.entries(g.attributes).sort(([a], [b]) =>
      a.localeCompare(b),
    )) {
      hash.update(name);
      bytes += a.array.byteLength;
      const bits = new Uint32Array(
          a.array.buffer,
          a.array.byteOffset,
          a.array.length,
        ),
        expanded = new Uint32Array((g.index?.count ?? a.count) * a.itemSize);
      for (let i = 0; i < (g.index?.count ?? a.count); i++) {
        const vertex = g.index?.getX(i) ?? i;
        for (let j = 0; j < a.itemSize; j++)
          expanded[i * a.itemSize + j] = bits[vertex * a.itemSize + j];
      }
      hash.update(Buffer.from(expanded.buffer));
    }
  });
  return {
    sha256: hash.digest("hex"),
    attributeAndIndexBytes: bytes,
    vertices,
    triangles,
    indexedMeshes,
  };
}
for (const s of manifest.sectors) {
  const data = JSON.parse(fs.readFileSync(`public/world/${s.id}.json`, "utf8"));
  const t0 = performance.now();
  const a = buildSector(data, false, false, undefined, false, false);
  const t1 = performance.now();
  const b = buildSector(data, false, false, undefined, false, true);
  const t2 = performance.now();
  const before = fingerprint(a),
    after = fingerprint(b);
  if (before.sha256 !== after.sha256 || before.triangles !== after.triangles)
    throw Error("Changed ordered triangle stream: " + s.id);
  rows.push({
    id: s.id,
    before,
    after,
    expandedBuildMs: t1 - t0,
    indexedBuildMs: t2 - t1,
  });
  disposeSector(a);
  disposeSector(b);
  if (rows.length % 20 === 0) console.log("EXACT STREAMS", rows.length);
}
const sum = (
  key: "before" | "after",
  metric: "attributeAndIndexBytes" | "vertices" | "triangles",
) => rows.reduce((n, r) => n + r[key][metric], 0);
const report = {
  sectors: rows.length,
  orderedTriangleAttributesBitIdentical: true,
  beforeBytes: sum("before", "attributeAndIndexBytes"),
  afterBytes: sum("after", "attributeAndIndexBytes"),
  beforeVertices: sum("before", "vertices"),
  afterVertices: sum("after", "vertices"),
  triangles: sum("before", "triangles"),
  expandedBuildMs: rows.reduce((n, r) => n + r.expandedBuildMs, 0),
  indexedBuildMs: rows.reduce((n, r) => n + r.indexedBuildMs, 0),
  method:
    "Actual Three.js full-detail mesh pairs; SHA256 covers ordered expanded Float32 position/normal/color/other attributes. Byte totals are CPU typed-array attribute+index storage across all 180 cells, not simultaneous residency or GPU driver memory. Shared instanced vegetation/lines excluded; unchanged by this option. One sequential construction sample per cell includes JIT/GC effects, not isolated microbenchmark timings.",
  rows,
};
fs.writeFileSync(
  `${out}/full-mesh-identity.json`,
  JSON.stringify(report, null, 2),
);
console.log(JSON.stringify({ ...report, rows: undefined }));
