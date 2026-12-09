import fs from "node:fs";
fs.mkdirSync("data/chennai/character/study-02", { recursive: true });
import * as T from "three";
import { Walker, BODY, MAX_CATCHUP } from "../src/walking/controller";
import { Courier } from "../src/walking/character";
import { gaitParameters } from "../src/walking/motion";
const ground = { floor: () => 0, blocked: () => false };
const schedules: Record<string, number[]> = {};
for (const hz of [15, 20, 30, 60, 120])
  schedules[String(hz)] = Array(hz * 3).fill(1 / hz);
let elapsed = 0,
  i = 0;
const irregular: number[] = [];
while (elapsed < 3 - 1e-9) {
  const dt = Math.min(
    [0.016, 0.084, 0.031, 0.05, 0.12, 0.009, 0.066][i++ % 7],
    3 - elapsed,
  );
  irregular.push(dt);
  elapsed += dt;
}
schedules.irregular = irregular;
const timing = Object.entries(schedules).map(([schedule, frames]) => {
  const w = new Walker(0, 0, 0),
    j = new Walker(0, 0, 0);
  let t = 0,
    apex = 0,
    landing = 0;
  frames.forEach((dt, i) => {
    w.step(dt, { x: 0, z: -1, sprint: false, jump: false }, ground);
    j.step(dt, { x: 0, z: 0, sprint: false, jump: i === 0 }, ground);
    t += dt;
    apex = Math.max(apex, j.y);
    if (j.grounded && j.jumps && !landing) landing = t;
  });
  return {
    schedule,
    elapsedSeconds: t,
    simulationSeconds: w.simulationTime,
    distanceMetres: w.distance,
    sampledJumpApexMetres: apex,
    observedLandingSeconds: landing,
    frameUncertaintySeconds: Math.max(...frames),
  };
});
const planting = [BODY.walk, BODY.sprint].map((speed) => {
  const c = new Courier(new T.Scene());
  let previous: number[][] | null = null,
    planted = [false, false],
    slip = 0,
    error = 0,
    reach = 0;
  for (let i = 0; i < 480; i++) {
    const t = i / 120;
    c.root.position.z = -speed * t;
    c.update(1 / 120, speed, true, 0, 5, t, speed / 120);
    const feet = c.sampleFeet();
    if (i > 120)
      for (let f = 0; f < 2; f++)
        if (c.pose.feet[f].planted) {
          error = Math.max(error, Math.abs(feet[f][1]));
          reach = Math.max(reach, c.pose.reachErrors[f]);
          if (planted[f] && previous)
            slip = Math.max(
              slip,
              Math.hypot(
                feet[f][0] - previous[f][0],
                feet[f][2] - previous[f][2],
              ) * 120,
            );
        }
    previous = feet;
    planted = c.pose.feet.map((f) => f.planted);
  }
  return {
    speedMetresPerSecond: speed,
    strideMetres: gaitParameters(speed).stride,
    stepsPerSecond: (2 * speed) / gaitParameters(speed).stride,
    maxSteadySoleHeightErrorMetres: error,
    maxSteadyStanceSlipMetresPerSecond: slip,
    maxIKReachErrorMetres: reach,
  };
});
const report = {
  method:
    "Deterministic flat-ground controller schedules and actual rendered-joint sole transforms after one-second warm-up. Planting does not cover turns, acceleration, terrain steps or reference fidelity.",
  timing,
  planting,
  stallCatchupCapSeconds: MAX_CATCHUP,
  referenceConstants: "Unknown; no exact physics/backend match claimed",
};
fs.writeFileSync(
  "data/chennai/character/study-02/numerical-metrics.json",
  JSON.stringify(report, null, 2),
);
console.log(JSON.stringify(report, null, 2));
