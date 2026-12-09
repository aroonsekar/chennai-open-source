import fs from "node:fs";
import * as T from "three";
import { buildSector, disposeSector } from "../src/world/rendering/sector";
const id = "utm44-209-709";
const dataRoot =
  process.env.WORLD_EXTENSION_DATA_ROOT ??
  "data/chennai/experiments/south-01/world";
const data = JSON.parse(fs.readFileSync(`${dataRoot}/${id}.json`, "utf8"));
const root = buildSector(data, true);
const roadColour = new T.Color("#858b85");
const triangles: number[][][] = [];
root.traverse((o) => {
  if (!(o instanceof T.Mesh) || o.name !== "surfaces") return;
  const p = o.geometry.getAttribute("position"),
    c = o.geometry.getAttribute("color"),
    index = o.geometry.index;
  const count = index?.count ?? p.count;
  for (let j = 0; j < count; j += 3) {
    const ids = [0, 1, 2].map((k) => (index ? index.getX(j + k) : j + k));
    if (
      !ids.every(
        (i) =>
          Math.abs(c.getX(i) - roadColour.r) +
            Math.abs(c.getY(i) - roadColour.g) +
            Math.abs(c.getZ(i) - roadColour.b) <
          0.00001,
      )
    )
      continue;
    triangles.push(
      ids.map((i) => [
        data.origin[0] + p.getX(i),
        data.origin[1] - p.getZ(i),
        p.getY(i),
      ]),
    );
  }
});
fs.writeFileSync(
  process.env.WORLD_EXTENSION_TRIANGLES ??
    "data/chennai/experiments/south-01/diagnostic-road-triangles.json",
  JSON.stringify({ id, triangles }),
);
console.log("Actual road triangles", triangles.length);
disposeSector(root);
