import test from "node:test";
import assert from "node:assert/strict";
import fs from "node:fs";
import { createHash } from "node:crypto";
import * as T from "three";
import { exactIndex } from "../src/world/rendering/exact-index";
import { buildSector, disposeSector } from "../src/world/rendering/sector";
function streamHash(g: T.BufferGeometry) {
  const h = createHash("sha256");
  for (const [name, a] of Object.entries(g.attributes).sort(([a], [b]) =>
    a.localeCompare(b),
  )) {
    h.update(name);
    const values = a.array as Float32Array;
    const bits = new Uint32Array(
      values.buffer,
      values.byteOffset,
      values.length,
    );
    const expanded = new Uint32Array((g.index?.count ?? a.count) * a.itemSize);
    for (let i = 0; i < (g.index?.count ?? a.count); i++) {
      const vertex = g.index?.getX(i) ?? i;
      for (let axis = 0; axis < a.itemSize; axis++)
        expanded[i * a.itemSize + axis] = bits[vertex * a.itemSize + axis];
    }
    h.update(Buffer.from(expanded.buffer));
  }
  return h.digest("hex");
}
test("exact indexing retains distinct face normals and every ordered attribute bit", () => {
  const g = new T.BoxGeometry(2, 3, 4).toNonIndexed();
  const original = streamHash(g),
    count = g.getAttribute("position").count;
  exactIndex(g);
  assert.ok(g.index);
  assert.ok(g.getAttribute("position").count < count);
  assert.equal(streamHash(g), original);
  assert.equal(g.index.count, count);
  g.dispose();
});
test("indexed Chennai sector preserves actual triangle attributes and ray intersections", () => {
  const data = JSON.parse(
    fs.readFileSync("public/world/utm44-210-721.json", "utf8"),
  );
  const a = buildSector(
    data,
    false,
    false,
    { center: [1000, 1000], radius: 900 },
    false,
    false,
  );
  const b = buildSector(
    data,
    false,
    false,
    { center: [1000, 1000], radius: 900 },
    false,
    true,
  );
  let before = 0,
    after = 0,
    encoded = 0;
  a.traverse((o) => {
    if (!(o instanceof T.Mesh) || o instanceof T.InstancedMesh) return;
    const other = b.getObjectByName(o.name) as T.Mesh;
    assert.equal(streamHash(other.geometry), streamHash(o.geometry), o.name);
    before += o.geometry.getAttribute("position").count;
    after += other.geometry.getAttribute("position").count;
    if (other.geometry.index) encoded++;
  });
  assert.ok(encoded > 0);
  assert.ok(after < before);
  a.updateMatrixWorld(true);
  b.updateMatrixWorld(true);
  const ray = new T.Raycaster(
    new T.Vector3(1000, 1000, 1000),
    new T.Vector3(0, -1, 0),
  );
  assert.deepEqual(
    ray.intersectObject(b, true).map((h) => h.point.toArray()),
    ray.intersectObject(a, true).map((h) => h.point.toArray()),
  );
  disposeSector(a);
  disposeSector(b);
});
