import { test } from "node:test";
import assert from "node:assert/strict";
import * as T from "three";
import { Courier } from "../src/walking/character";
import { Walker, BODY, MAX_CATCHUP } from "../src/walking/controller";
import { gaitParameters, selectLOD } from "../src/walking/motion";
const flat = { floor: () => 0, blocked: () => false },
  input = { x: 0, z: -1, sprint: false, jump: false };
function frames(hz: number) {
  return Array.from({ length: hz * 3 }, () => 1 / hz);
}
function irregular() {
  const out: number[] = [];
  let t = 0,
    i = 0;
  const pattern = [0.016, 0.084, 0.031, 0.05, 0.12, 0.009, 0.066];
  while (t < 3 - 1e-9) {
    const dt = Math.min(pattern[i++ % pattern.length], 3 - t);
    out.push(dt);
    t += dt;
  }
  return out;
}
test("15/20/30/60/120 Hz and irregular frames preserve elapsed traversal and jump timing", () => {
  const results = [];
  for (const schedule of [15, 20, 30, 60, 120]
    .map(frames)
    .concat([irregular()])) {
    const w = new Walker(0, 0, 0),
      j = new Walker(0, 0, 0);
    let t = 0,
      landed = 0,
      apex = 0;
    for (let i = 0; i < schedule.length; i++) {
      const dt = schedule[i];
      w.step(dt, input, flat);
      j.step(dt, { ...input, z: 0, jump: i === 0 }, flat);
      t += dt;
      apex = Math.max(apex, j.y);
      if (j.grounded && j.jumps && !landed) landed = t;
    }
    assert.ok(Math.abs(w.simulationTime - 3) < 1e-8);
    assert.equal(j.jumps, 1);
    assert.ok(landed >= 0.54 && landed < 0.68);
    assert.ok(apex > 0.75 && apex < 0.88);
    results.push(w.distance);
  }
  assert.ok(Math.max(...results) - Math.min(...results) < 1e-8);
  const stall = new Walker(0, 0, 0);
  stall.step(20, { ...input, sprint: true }, flat);
  assert.ok(stall.distance <= BODY.sprint * MAX_CATCHUP);
  assert.ok(stall.simulationTime <= MAX_CATCHUP + 1e-8);
});
test("articulated stance soles remain planted at steady walk/run and knees remain anatomically bent", () => {
  for (const speed of [BODY.walk, BODY.sprint]) {
    const c = new Courier(new T.Scene());
    let previous: number[][] | null = null,
      planted = [false, false],
      maxSlip = 0,
      maxFloorError = 0,
      maxReach = 0;
    for (let i = 0; i < 480; i++) {
      const t = i / 120;
      c.root.position.z = -speed * t;
      c.update(1 / 120, speed, true, 0, 5, t, speed / 120);
      const feet = c.sampleFeet();
      if (i > 120)
        for (let f = 0; f < 2; f++) {
          if (c.pose.feet[f].planted) {
            maxFloorError = Math.max(maxFloorError, Math.abs(feet[f][1]));
            maxReach = Math.max(maxReach, c.pose.reachErrors[f]);
            if (planted[f] && previous)
              maxSlip = Math.max(
                maxSlip,
                Math.hypot(
                  feet[f][0] - previous[f][0],
                  feet[f][2] - previous[f][2],
                ) * 120,
              );
          }
        }
      previous = feet;
      planted = c.pose.feet.map((f) => f.planted);
      assert.ok(c.pose.knees.every((k) => k <= 0 && k > -2.7));
    }
    assert.ok(maxFloorError < 0.003, `Sole error ${maxFloorError}`);
    assert.ok(maxSlip < 0.01, `Stance slip ${maxSlip} m/s`);
    assert.ok(maxReach < 0.001);
    assert.ok((2 * speed) / gaitParameters(speed).stride < 4.3);
  }
});
test("LOD hysteresis prevents detail flicker around either transition", () => {
  let l = 0;
  for (const d of [13, 13.5, 13.9, 13.1]) {
    l = selectLOD(l, d);
    assert.equal(l, 0);
  }
  l = selectLOD(l, 14.2);
  assert.equal(l, 1);
  for (const d of [12.5, 13.9, 29, 29.9, 28]) assert.equal(selectLOD(l, d), 1);
  assert.equal(selectLOD(1, 30.1), 2);
  assert.equal(selectLOD(2, 27), 2);
  assert.equal(selectLOD(2, 25.9), 1);
  assert.equal(selectLOD(1, 11.9), 0);
});
