import { chromium } from "playwright";
import fs from "node:fs";
import assert from "node:assert/strict";
const out = "data/chennai/gameplay/junction-browser";
fs.mkdirSync(out, { recursive: true });
const browser = await chromium.launch({
  executablePath: process.env.CHROMIUM_PATH || "/usr/bin/chromium",
  args: [
    "--no-sandbox",
    "--enable-unsafe-swiftshader",
    "--use-gl=angle",
    "--use-angle=swiftshader",
  ],
});
const context = await browser.newContext({
  viewport: { width: 1280, height: 800 },
});
const page = await context.newPage(),
  errors = [],
  samples = [];
page.on("pageerror", (e) => errors.push(e.message));
page.on("console", (m) => {
  if (m.type() === "error") errors.push(m.text());
});
const state = () => page.evaluate(() => window.polamChennai);
const held = new Set();
async function keys(next) {
  for (const k of held)
    if (!next.includes(k)) {
      await page.keyboard.up(k);
      held.delete(k);
    }
  for (const k of next)
    if (!held.has(k)) {
      await page.keyboard.down(k);
      held.add(k);
    }
}
async function brake() {
  await keys(["Space"]);
  for (let i = 0; i < 30; i++) {
    await page.waitForTimeout(70);
    if (Math.abs((await state()).speed) < 0.1) break;
  }
  await keys([]);
}
function carrot(points, x, z, look = 3.5) {
  let best = Infinity,
    index = 0,
    t = 0;
  for (let i = 0; i < points.length - 1; i++) {
    const a = points[i],
      b = points[i + 1],
      dx = b[0] - a[0],
      dz = b[1] - a[1],
      u = Math.max(
        0,
        Math.min(
          1,
          ((x - a[0]) * dx + (z - a[1]) * dz) / (dx * dx + dz * dz || 1),
        ),
      ),
      d = Math.hypot(x - a[0] - dx * u, z - a[1] - dz * u);
    if (d < best) {
      best = d;
      index = i;
      t = u;
    }
  }
  for (let i = index; i < points.length - 1; i++) {
    const a =
        i === index
          ? [
              points[i][0] + (points[i + 1][0] - points[i][0]) * t,
              points[i][1] + (points[i + 1][1] - points[i][1]) * t,
            ]
          : points[i],
      b = points[i + 1],
      d = Math.hypot(b[0] - a[0], b[1] - a[1]);
    if (look <= d)
      return [
        a[0] + ((b[0] - a[0]) * look) / (d || 1),
        a[1] + ((b[1] - a[1]) * look) / (d || 1),
      ];
    look -= d;
  }
  return points.at(-1);
}
async function drive() {
  for (let i = 0; i < 1500; i++) {
    const s = await state(),
      d = Math.hypot(s.x - s.target.xy[0], s.z - s.target.xy[1]);
    if (d < 2.4) {
      await brake();
      return;
    }
    assert.equal(s.paused, false);
    assert.deepEqual(s.errors, []);
    const next = carrot(
        s.route.points,
        s.x,
        s.z,
        3.5 + Math.abs(s.speed) * 0.2,
      ),
      want = Math.atan2(s.x - next[0], s.z - next[1]),
      angle = Math.atan2(Math.sin(want - s.yaw), Math.cos(want - s.yaw)),
      limit = Math.min(
        d < 12 ? 2.7 : 8,
        Math.abs(angle) > 0.8 ? 1.8 : Math.abs(angle) > 0.35 ? 3.2 : 8,
      ),
      input = [];
    if (Math.abs(angle) > 0.045)
      input.push(angle > 0 ? "ArrowLeft" : "ArrowRight");
    if (s.speed > limit + 0.2) input.push("Space");
    else input.push("ArrowUp");
    await keys(input);
    if (i % 10 === 0)
      samples.push({
        phase: s.phase,
        x: s.x,
        z: s.z,
        y: s.y,
        yaw: s.yaw,
        speed: s.speed,
        collisions: s.collisions,
        distance: d,
      });
    await page.waitForTimeout(75);
  }
  throw Error("Actual keyboard route failed: " + JSON.stringify(await state()));
}
try {
  await page.goto("http://127.0.0.1:5175/auto.html");
  await page.waitForFunction(
    () => window.polamChennai,
    {},
    { timeout: 120000 },
  );
  await drive();
  await page.keyboard.press("KeyE");
  await page.waitForTimeout(150);
  await drive();
  await page.keyboard.press("KeyE");
  await page.waitForFunction(() => window.polamChennai.phase === "pickup");
  // Only destination randomness is fixed for a reproducible multi-junction ride.
  // All movement, boarding and drop-off still use actual keyboard controls.
  await page.evaluate(() => {
    window.restoreRandom = Math.random;
    Math.random = () => 0.85;
  });
  await page.keyboard.press("KeyE");
  await page.waitForTimeout(150);
  await page.evaluate(() => {
    Math.random = window.restoreRandom;
    delete window.restoreRandom;
  });
  const start = await state();
  console.log("JUNCTION RIDE", start.target.name, start.route.length);
  assert.equal(start.phase, "riding");
  assert.ok(start.route.length > 300);
  await drive();
  const arrived = await state();
  await page.keyboard.press("KeyE");
  await page.waitForTimeout(150);
  const paid = await state();
  assert.equal(paid.save.trips, 2);
  assert.equal(paid.phase, "paid");
  assert.ok(paid.distanceTravelled > 400);
  assert.deepEqual(errors, []);
  await page.screenshot({ path: `${out}/completed.png` });
  fs.writeFileSync(
    `${out}/report.json`,
    JSON.stringify(
      {
        method:
          "Actual keyboard drives introductory ride then a longer multi-junction ride. Destination randomness alone is temporarily fixed to .85 for repeatability; no position, speed, ride state or collision shortcuts. Read-only telemetry guides steering. Cloud Chromium software WebGL.",
        start,
        arrived,
        paid,
        samples,
        errors,
      },
      null,
      2,
    ),
  );
  console.log(
    "MULTI-JUNCTION PASS",
    paid.save,
    paid.distanceTravelled,
    paid.collisions,
  );
} catch (e) {
  fs.writeFileSync(
    `${out}/failure.json`,
    JSON.stringify(
      { state: await state(), samples, error: String(e) },
      null,
      2,
    ),
  );
  await page.screenshot({ path: `${out}/failure.png` });
  throw e;
} finally {
  await browser.close();
}
