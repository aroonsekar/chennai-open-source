import { test } from "node:test";
import assert from "node:assert/strict";
import * as T from "three";
import { trianglePositions } from "../src/world/validation/landmark";

test("landmark export preserves all indexed triangles and their physical surface area", () => {
  const indexed = new T.BoxGeometry(2, 3, 4);
  const expanded = indexed.toNonIndexed();
  const values = trianglePositions(indexed);
  assert.equal(values.length, 12 * 9);
  assert.deepEqual(values, trianglePositions(expanded));
  let area = 0;
  for (let i = 0; i < values.length; i += 9) {
    const a = new T.Vector3().fromArray(values, i);
    const b = new T.Vector3().fromArray(values, i + 3);
    const c = new T.Vector3().fromArray(values, i + 6);
    area += b.sub(a).cross(c.sub(a)).length() / 2;
  }
  assert.equal(area, 2 * (2 * 3 + 2 * 4 + 3 * 4));
  assert.equal(indexed.getAttribute("position").count, 24);
  assert.equal(indexed.getIndex()!.count, 36);
  indexed.dispose();
  expanded.dispose();
});
