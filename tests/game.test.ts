import { test } from "node:test";
import assert from "node:assert/strict";
import { Ride, stops, destination, validateSave } from "../src/game";
test("ride requires stopped proximity, changes destination, pays once and repeats", () => {
  const r = new Ride({ earnings: 0, trips: 0 }, () => 0);
  assert.equal(r.interact(5, 0), false);
  assert.equal(r.interact(0, 1), false);
  assert.equal(r.interact(0, -2), false);
  assert.equal(r.interact(0, 0), "boarded");
  assert.notEqual(r.target, r.pickup);
  assert.equal(r.save.earnings, 0);
  assert.equal(r.interact(40, 0), false);
  assert.equal(r.interact(0, 0), "paid");
  const amount = r.save.earnings;
  assert.ok(amount > 0);
  assert.equal(r.save.trips, 1);
  assert.equal(r.interact(0, 0), "boarded");
  assert.equal(r.save.earnings, amount);
  assert.equal(r.phase, "riding");
});
test("every destination is distinct and on connected street grid", () => {
  for (let i = 0; i < stops.length; i++)
    for (let n = 0; n <= 100; n++) {
      const d = destination(i, () => n / 100);
      assert.ok(d >= 0 && d < stops.length);
      assert.notEqual(d, i);
      assert.ok([0, 48, -48].includes(stops[d].x));
      assert.ok([0, 48, -48].includes(stops[d].z));
    }
});
test("corrupt saves fall back without restoring rides", () => {
  for (const s of [
    null,
    {},
    "bad",
    { earnings: -1, trips: 0 },
    { earnings: NaN, trips: 0 },
    { earnings: 5, trips: 1.5 },
  ])
    assert.deepEqual(validateSave(s), { earnings: 0, trips: 0 });
  assert.deepEqual(validateSave({ earnings: 100, trips: 2, phase: "riding" }), {
    earnings: 100,
    trips: 2,
  });
  assert.equal(new Ride({ earnings: 100, trips: 2 }).phase, "pickup");
});
