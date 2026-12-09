import { chromium } from "playwright";
import fs from "node:fs";
import assert from "node:assert/strict";
const out = process.env.BROWSER_OUT || "data/chennai/character/browser";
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
  }),
  p = await context.newPage(),
  errors = [],
  samples = [];
p.on("pageerror", (e) => errors.push(e.message));
p.on("console", (m) => {
  if (m.type() === "error") errors.push(m.text());
});
const state = () => p.evaluate(() => window.polamWalker);
const held = new Set();
async function keys(next) {
  for (const k of held)
    if (!next.includes(k)) {
      await p.keyboard.up(k);
      held.delete(k);
    }
  for (const k of next)
    if (!held.has(k)) {
      await p.keyboard.down(k);
      held.add(k);
    }
}
async function stop() {
  await keys([]);
  await p.waitForFunction(() => window.polamWalker.speed < 0.2);
}
async function walk() {
  for (let i = 0; i < 1200; i++) {
    const s = await state(),
      dx = s.target.xy[0] - s.x,
      dz = s.target.xy[1] - s.z,
      d = Math.hypot(dx, dz);
    if (d < 2) {
      await stop();
      return;
    }
    const want = Math.atan2(-dx, -dz),
      delta = Math.atan2(
        Math.sin(want - s.cameraYaw),
        Math.cos(want - s.cameraYaw),
      );
    if (Math.abs(delta) > 0.06) {
      await p.mouse.move(640, 360);
      await p.mouse.down();
      await p.mouse.move(640 - delta / 0.006, 360, { steps: 2 });
      await p.mouse.up();
    }
    await keys(d > 8 ? ["KeyW", "ShiftLeft"] : ["KeyW"]);
    if (i % 12 === 0)
      samples.push({
        x: s.x,
        z: s.z,
        y: s.y,
        speed: s.speed,
        phase: s.phase,
        collisions: s.collisions,
      });
    await p.waitForTimeout(80);
  }
  throw Error("Walking route did not reach target");
}
try {
  await p.goto("http://127.0.0.1:5175/play.html");
  await p.waitForFunction(() => window.polamWalker, {}, { timeout: 120000 });
  await p.waitForTimeout(800);
  const initial = await state();
  assert.equal(initial.phase, "pickup");
  assert.equal(initial.body.height, 1.72);
  assert.equal(initial.lod, 0);
  await p.screenshot({ path: `${out}/desktop.png` });
  await p.keyboard.press("KeyE");
  assert.equal((await state()).phase, "pickup");
  // Observe an actual jump arc, then land before collecting.
  await p.keyboard.down("Space");
  let highest = initial.y;
  for (let i = 0; i < 30; i++) {
    await p.waitForTimeout(45);
    highest = Math.max(highest, (await state()).y);
  }
  await p.keyboard.up("Space");
  await p.waitForFunction(() => window.polamWalker.grounded);
  assert.ok(highest > initial.y + 0.5);
  assert.equal((await state()).jumps, 1);
  await walk();
  await p.keyboard.press("KeyE");
  await p.waitForTimeout(180);
  assert.equal((await state()).phase, "riding");
  await p.screenshot({ path: `${out}/carrying.png` });
  await walk();
  await p.keyboard.press("KeyE");
  await p.waitForTimeout(180);
  const paid = await state();
  assert.equal(paid.phase, "paid");
  assert.equal(paid.save.trips, 1);
  assert.ok(paid.distance > 90);
  await p.keyboard.press("KeyE");
  assert.deepEqual((await state()).save, paid.save);
  await p.screenshot({ path: `${out}/delivered.png` });
  console.log("DELIVERY", paid.save, paid.distance, paid.collisions);
  await p.mouse.move(640, 300);
  await p.mouse.wheel(0, 1000);
  await p.waitForTimeout(700);
  assert.equal((await state()).lod, 1);
  await p.mouse.wheel(0, 2000);
  await p.waitForTimeout(700);
  assert.equal((await state()).lod, 2);
  await p.screenshot({ path: `${out}/overview.png` });
  await p.mouse.wheel(0, -2680);
  await p.waitForTimeout(500);
  assert.equal((await state()).lod, 0);
  // Simultaneous joystick + run + jump, actual CDP touch events and cancellation.
  await p.setViewportSize({ width: 390, height: 844 });
  assert.ok(
    await p.evaluate(() => document.documentElement.scrollWidth <= innerWidth),
  );
  const stick = await p.locator("#stick").boundingBox(),
    run = await p.locator('[data-hold="sprint"]').boundingBox(),
    jump = await p.locator('[data-hold="jump"]').boundingBox(),
    cdp = await context.newCDPSession(p);
  await cdp.send("Emulation.setTouchEmulationEnabled", {
    enabled: true,
    maxTouchPoints: 5,
  });
  const before = await state();
  await cdp.send("Input.dispatchTouchEvent", {
    type: "touchStart",
    touchPoints: [
      { x: stick.x + 52, y: stick.y + 15, id: 1 },
      { x: run.x + run.width / 2, y: run.y + 20, id: 2 },
      { x: jump.x + 20, y: jump.y + 20, id: 3 },
    ],
  });
  await p.waitForTimeout(500);
  const touch = await state();
  assert.equal(touch.pointers, 3);
  assert.ok(touch.speed > 0);
  assert.ok(touch.jumps > before.jumps);
  await cdp.send("Input.dispatchTouchEvent", {
    type: "touchCancel",
    touchPoints: [],
  });
  assert.equal((await state()).pointers, 0);
  await stop();
  await p.waitForFunction(() => window.polamWalker.grounded);
  await p.screenshot({ path: `${out}/mobile.png` });
  await keys(["KeyW"]);
  await p.evaluate(() => window.dispatchEvent(new Event("blur")));
  assert.equal((await state()).paused, true);
  assert.equal((await state()).keys.length, 0);
  await keys([]);
  await p.locator("#resume").click();
  await p.evaluate(() => {
    Object.defineProperty(document, "hidden", {
      configurable: true,
      get: () => true,
    });
    document.dispatchEvent(new Event("visibilitychange"));
  });
  const hidden = await state();
  await p.waitForTimeout(150);
  assert.equal((await state()).x, hidden.x);
  await p.evaluate(() => {
    delete document.hidden;
    document.dispatchEvent(new Event("visibilitychange"));
  });
  await p.locator("#resume").click();
  await p.keyboard.press("KeyR");
  assert.equal((await state()).save.trips, 1);
  await p.selectOption("#quality", "medium");
  await p.waitForTimeout(500);
  await p.reload();
  await p.waitForFunction(() => window.polamWalker, {}, { timeout: 120000 });
  const reloaded = await state();
  assert.equal(reloaded.phase, "pickup");
  assert.deepEqual(reloaded.save, paid.save);
  assert.equal(reloaded.quality, "medium");
  assert.deepEqual(errors, []);
  await p.goto("http://127.0.0.1:5175/auto.html");
  await p.waitForFunction(() => window.polamChennai, {}, { timeout: 120000 });
  assert.equal((await p.evaluate(() => window.polamChennai)).phase, "pickup");
  fs.writeFileSync(
    `${out}/report.json`,
    JSON.stringify(
      {
        method:
          "Production Chromium SwiftShader. Actual keyboard walk/run/jump/interaction; mouse orbit/zoom; CDP simultaneous joystick/run/jump. No movement or ride-state mutation. Synthetic blur/visibility events. Original auto route smoke checked.",
        initial,
        highestJumpY: highest,
        paid,
        touch,
        reloaded,
        samples,
        errors,
      },
      null,
      2,
    ),
  );
  console.log("WALKING BROWSER PASS");
} catch (e) {
  fs.writeFileSync(
    `${out}/failure.json`,
    JSON.stringify(
      { error: String(e), state: await state(), samples, errors },
      null,
      2,
    ),
  );
  await p.screenshot({ path: `${out}/failure.png` });
  throw e;
} finally {
  await browser.close();
}
