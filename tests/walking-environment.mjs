import { chromium } from "playwright";
import fs from "node:fs";
import assert from "node:assert/strict";
const browser = await chromium.launch({
  executablePath: process.env.CHROMIUM_PATH || "/usr/bin/chromium",
  args: [
    "--no-sandbox",
    "--enable-unsafe-swiftshader",
    "--use-gl=angle",
    "--use-angle=swiftshader",
  ],
});
const page = await browser.newPage({ viewport: { width: 1280, height: 800 } }),
  out = process.env.BROWSER_OUT || "data/chennai/character/browser",
  errors = [];
page.on("pageerror", (e) => errors.push(e.message));
const state = () => page.evaluate(() => window.polamWalker);
try {
  await page.goto("http://127.0.0.1:5175/play.html");
  await page.waitForFunction(() => window.polamWalker, {}, { timeout: 120000 });
  const start = await state(),
    target = [3523.5469821644365, 830.9221817930229],
    yaw = Math.atan2(start.x - target[0], start.z - target[1]),
    turn = Math.atan2(
      Math.sin(yaw - start.cameraYaw),
      Math.cos(yaw - start.cameraYaw),
    );
  await page.mouse.move(640, 350);
  await page.mouse.down();
  await page.mouse.move(640 - turn / 0.006, 350, { steps: 5 });
  await page.mouse.up();
  await page.keyboard.down("KeyW");
  await page.keyboard.down("ShiftLeft");
  for (let i = 0; i < 300; i++) {
    await page.waitForTimeout(100);
    if ((await state()).collisions > 0) break;
  }
  await page.keyboard.up("KeyW");
  await page.keyboard.up("ShiftLeft");
  await page.waitForFunction(() => window.polamWalker.speed < 0.15);
  const wall = await state();
  assert.ok(
    wall.collisions > 0,
    "Real mapped building should block forward motion",
  );
  assert.ok(
    wall.distance > 8,
    "Walk across the verge before reaching the building",
  );
  // Put camera toward the mapped building to check collision shortening.
  for (let i = 0; i < 3; i++) {
    await page.mouse.move(640, 350);
    await page.mouse.down();
    await page.mouse.move(640 - Math.PI / 3 / 0.006, 350, { steps: 3 });
    await page.mouse.up();
  }
  await page.waitForTimeout(1000);
  const camera = await state();
  assert.ok(
    camera.cameraDistance < 2,
    "Camera must shorten before entering building",
  );
  assert.equal(
    camera.cameraBlocked,
    false,
    "Camera must stay outside the mapped wall",
  );
  assert.equal(
    camera.characterVisible,
    false,
    "Compressed camera must not be obstructed by the courier body",
  );
  await page.screenshot({ path: `${out}/wall-camera.png` });
  await page.keyboard.press("KeyR");
  const reset = await state();
  assert.ok(Math.hypot(reset.x - wall.x, reset.z - wall.z) > 1);
  assert.equal(reset.save.trips, 0);
  await page.reload();
  await page.waitForFunction(() => window.polamWalker, {}, { timeout: 120000 });
  const presets = [];
  for (const quality of ["low", "medium", "high"]) {
    await page.selectOption("#quality", quality);
    await page.waitForTimeout(1200);
    await page.waitForFunction(() => window.polamWalker.pending === 0);
    const stats = await page.evaluate(async () => {
      const times = [];
      let last = 0;
      await new Promise((resolve) => {
        const tick = (t) => {
          if (last) times.push(t - last);
          last = t;
          if (times.length < 120) requestAnimationFrame(tick);
          else resolve();
        };
        requestAnimationFrame(tick);
      });
      const sorted = [...times].sort((a, b) => a - b),
        mean = times.reduce((a, b) => a + b, 0) / times.length,
        s = window.polamWalker;
      return {
        meanFrameMs: mean,
        p95FrameMs: sorted[114],
        fps: 1000 / mean,
        drawCalls: s.drawCalls,
        triangles: s.triangles,
        resident: s.resident,
        collisionCells: s.collisionCells,
        heap: performance.memory?.usedJSHeapSize ?? null,
      };
    });
    presets.push({ quality, ...stats });
  }
  assert.deepEqual(errors, []);
  fs.writeFileSync(
    `${out}/environment-report.json`,
    JSON.stringify(
      {
        method:
          "Actual keyboard movement toward pinned source building w1169802932; no position mutation. Dragged camera into building direction, then used ordinary R recovery. Stationary 120-frame rAF samples per quality in Cloud Chromium SwiftShader, not physical GPU performance.",
        start,
        wall,
        camera,
        reset,
        presets,
        errors,
      },
      null,
      2,
    ),
  );
  console.log("WALL, CAMERA, RESET AND PERFORMANCE PASS", presets);
} catch (e) {
  await page.screenshot({ path: `${out}/environment-failure.png` });
  console.log(await state());
  throw e;
} finally {
  await browser.close();
}
