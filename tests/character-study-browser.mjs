import { chromium } from "playwright";
import fs from "node:fs";
import assert from "node:assert/strict";
const out = "data/chennai/character/study-02";
fs.mkdirSync(out, { recursive: true });
const b = await chromium.launch({
  executablePath: process.env.CHROMIUM_PATH || "/usr/bin/chromium",
  args: [
    "--no-sandbox",
    "--enable-unsafe-swiftshader",
    "--use-gl=angle",
    "--use-angle=swiftshader",
  ],
});
const p = await b.newPage({ viewport: { width: 1280, height: 900 } }),
  errors = [];
p.on("pageerror", (e) => errors.push(e.message));
const captures = [];
async function shot(name) {
  await p.screenshot({ path: `${out}/${name}.png` });
  captures.push(name);
}
async function scrub(t) {
  await p.locator("#time").evaluate((e, t) => {
    e.value = String(t);
    e.dispatchEvent(new Event("input"));
  }, t);
  await p.waitForTimeout(80);
}
try {
  await p.goto("http://127.0.0.1:5175/character.html");
  await p.waitForFunction(() => window.characterStudy);
  for (const view of ["front", "side", "back", "quarter"]) {
    await p.selectOption("#view", view);
    await scrub(0);
    await shot(`compare-${view}`);
  }
  await p.selectOption("#view", "side");
  for (const motion of ["walk", "run", "jump"]) {
    await p.selectOption("#motion", motion);
    for (const [i, t] of [0, 0.12, 0.24, 0.36, 0.48, 0.6].entries()) {
      await scrub(t);
      await shot(`${motion}-${i}`);
    }
  }
  await p.selectOption("#motion", "play");
  if (await p.evaluate(() => window.characterStudy.frozen))
    await p.locator("#freeze").click();
  await p.locator("canvas").click();
  await shot("scale-yard");
  await p.keyboard.press("Space");
  await p.waitForTimeout(900);
  assert.equal((await p.evaluate(() => window.characterStudy)).jumps, 1);
  await p.keyboard.down("KeyW");
  await p.waitForTimeout(1000);
  await p.keyboard.up("KeyW");
  assert.ok(
    Math.hypot(
      ...(await p.evaluate(() => [
        window.characterStudy.x,
        window.characterStudy.z,
      ])),
    ) > 1,
  );
  await p.keyboard.press("KeyR");
  // Actual input in the production game. This observer does not alter game state or time.
  await p.goto("http://127.0.0.1:5175/play.html");
  await p.waitForFunction(
    () => window.polamWalker && window.polamWalker.pending === 0,
    {},
    { timeout: 120000 },
  );
  await p.waitForTimeout(1000);
  await p.evaluate(() => {
    window.studyFrames = [];
    window.studyObserve = true;
    const tick = (t) => {
      if (!window.studyObserve) return;
      const s = window.polamWalker;
      window.studyFrames.push({
        t,
        x: s.x,
        z: s.z,
        y: s.y,
        distance: s.distance,
        sim: s.simulationSeconds,
        grounded: s.grounded,
        jumps: s.jumps,
        speed: s.speed,
        drawCalls: s.drawCalls,
        triangles: s.triangles,
      });
      requestAnimationFrame(tick);
    };
    requestAnimationFrame(tick);
  });
  const start = await p.evaluate(() => ({
    t: performance.now(),
    ...window.polamWalker,
  }));
  await p.keyboard.down("KeyW");
  await p.waitForTimeout(3000);
  await p.keyboard.up("KeyW");
  const end = await p.evaluate(() => ({
    t: performance.now(),
    ...window.polamWalker,
  }));
  await p.waitForFunction(() => window.polamWalker.speed < 0.05);
  await p.keyboard.press("Space");
  await p.waitForFunction(
    (j) => window.polamWalker.jumps > j && window.polamWalker.grounded,
    start.jumps,
    { timeout: 10000 },
  );
  await p.waitForTimeout(200);
  const frames = await p.evaluate(() => {
    window.studyObserve = false;
    return window.studyFrames;
  });
  const jump = frames.filter((f) => f.jumps > start.jumps),
    air = jump.filter((f) => !f.grounded),
    land = jump.find((f) => f.grounded && f.t > air[0]?.t);
  fs.writeFileSync(
    `${out}/timing-observation.json`,
    JSON.stringify({ start, end, frames }, null, 2),
  );
  assert.ok(
    air.length > 0 && land,
    "Actual Space input must leave ground and land",
  );
  const times = frames.slice(1).map((f, i) => f.t - frames[i].t),
    mean = times.reduce((a, b) => a + b, 0) / times.length;
  const metrics = {
    method:
      "Cloud Chromium SwiftShader; actual W for ~3 wall-clock seconds, release, Space; rAF observer only, no position/time mutations. Pose gallery is explicitly a deterministic fixture, not traversal evidence.",
    errors,
    captures,
    traversal: {
      wallSeconds: (end.t - start.t) / 1000,
      simulationSeconds: end.simulationSeconds - start.simulationSeconds,
      distance: end.distance - start.distance,
      collisions: end.collisions - start.collisions,
    },
    jump: {
      observedAirSeconds: (land.t - air[0].t) / 1000,
      maximumHeight: Math.max(...air.map((f) => f.y)) - start.y,
      samplingUncertaintySeconds:
        Math.max(
          ...frames
            .slice(1)
            .filter((f) => f.t >= air[0].t && f.t <= land.t)
            .map((f) => f.t - frames[frames.indexOf(f) - 1].t),
        ) / 1000,
    },
    performance: {
      meanFrameMs: mean,
      fps: 1000 / mean,
      drawCalls: frames.at(-1).drawCalls,
      triangles: frames.at(-1).triangles,
    },
    frames,
  };
  assert.ok(metrics.traversal.distance > 4);
  assert.deepEqual(errors, []);
  fs.writeFileSync(
    `${out}/browser-timing.json`,
    JSON.stringify(metrics, null, 2),
  );
  await shot("current-game");
  console.log(
    JSON.stringify(
      { ...metrics, frames: frames.length, captures: captures.length },
      null,
      2,
    ),
  );
} finally {
  await b.close();
}
