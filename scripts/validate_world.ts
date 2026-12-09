import fs from "node:fs";
import * as T from "three";
import { buildSector, disposeSector } from "../src/world/rendering/sector";
import type { SectorData, Manifest } from "../src/world/types";
const dataRoot = process.env.WORLD_DATA_ROOT ?? "public/world";
const manifest: Manifest = JSON.parse(
  fs.readFileSync(`${dataRoot}/manifest.json`, "utf8"),
);
const rows = [];
for (const sector of manifest.sectors) {
  const data: SectorData = JSON.parse(
    fs.readFileSync(`${dataRoot}/${sector.id}.json`, "utf8"),
  );
  const root = buildSector(data);
  let vertices = 0,
    nonFinite = 0,
    steep = 0,
    maxSlope = 0;
  const worst: { x: number; z: number; slope: number; area: number }[] = [];
  root.traverse((o) => {
    if (!(o instanceof T.Mesh || o instanceof T.LineSegments)) return;
    const p = o.geometry.getAttribute("position");
    vertices += p.count;
    for (let i = 0; i < p.count; i++)
      if (!Number.isFinite(p.getX(i) + p.getY(i) + p.getZ(i))) nonFinite++;
    if (o.name !== "surfaces" && o.name !== "road-surfaces") return;
    const index = o.geometry.index;
    for (let i = 0; i < (index?.count ?? p.count); i += 3) {
      const ia = index?.getX(i) ?? i,
        ib = index?.getX(i + 1) ?? i + 1,
        ic = index?.getX(i + 2) ?? i + 2;
      const ax = p.getX(ib) - p.getX(ia),
        ay = p.getY(ib) - p.getY(ia),
        az = p.getZ(ib) - p.getZ(ia);
      const bx = p.getX(ic) - p.getX(ia),
        by = p.getY(ic) - p.getY(ia),
        bz = p.getZ(ic) - p.getZ(ia);
      const nx = ay * bz - az * by,
        ny = az * bx - ax * bz,
        nz = ax * by - ay * bx,
        area = Math.abs(ny) / 2;
      if (area < 0.01) continue;
      const slope = Math.hypot(nx, nz) / Math.abs(ny);
      maxSlope = Math.max(maxSlope, slope);
      if (slope > 0.1) {
        steep++;
        if (worst.length < 10)
          worst.push({ x: p.getX(ia), z: p.getZ(ia), slope, area });
      }
    }
  });
  if (nonFinite)
    throw Error(`${sector.id}: ${nonFinite} non-finite mesh vertices`);
  rows.push({
    id: sector.id,
    vertices,
    nonFinite,
    roadTrianglesOver10Percent: steep,
    maxRoadTriangleSlope: maxSlope,
    worst,
  });
  disposeSector(root);
  if (rows.length % 20 === 0) console.log("MESH", rows.length);
}
const report = {
  sectors: rows.length,
  vertices: rows.reduce((n, r) => n + r.vertices, 0),
  nonFinite: rows.reduce((n, r) => n + r.nonFinite, 0),
  roadTrianglesOver10Percent: rows.reduce(
    (n, r) => n + r.roadTrianglesOver10Percent,
    0,
  ),
  maxRoadTriangleSlope: Math.max(...rows.map((r) => r.maxRoadTriangleSlope)),
  note: "Actual Three.js generated 3D meshes; stored position vertices count indexed vertices once, slopes follow index order. CPU geometry validation, not a GPU performance test. Slopes exclude degenerate projected triangles smaller than 0.01 m².",
  rows,
};
fs.writeFileSync(
  process.env.WORLD_MESH_REPORT ?? "data/chennai/validation/mesh-3d.json",
  JSON.stringify(report, null, 2),
);
console.log(JSON.stringify({ ...report, rows: undefined }));

if (report.roadTrianglesOver10Percent)
  throw Error("Road mesh slope acceptance failed; report retained");
