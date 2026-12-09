import { chromium } from "playwright";
import fs from "node:fs";
import assert from "node:assert/strict";
const out = "data/chennai/gameplay/browser";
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
  await page.waitForTimeout(500);
  const initial = await state();
  assert.equal(initial.phase, "pickup");
  assert.ok(initial.resident > 0 && initial.triangles > 0);
  assert.equal(initial.onboardVisible, false);
  assert.equal(initial.passengerVisible, true);
  await page.screenshot({
    path: `out/desktop-start.png`.replace("out/", out + "/"),
  });
  // Interaction from too far away must not board.
  await page.keyboard.press("KeyE");
  assert.equal((await state()).phase, "pickup");
  await drive();
  await page.keyboard.press("KeyE");
  await page.waitForTimeout(180);
  const boarded = await state();
  assert.equal(boarded.phase, "riding");
  assert.equal(boarded.onboardVisible, true);
  assert.equal(boarded.passengerVisible, false);
  assert.notDeepEqual(boarded.target.xy, initial.target.xy);
  await page.screenshot({ path: `${out}/aboard.png` });
  console.log("BOARDED", boarded.target.name, boarded.route.length);
  await drive();
  const arrived = await state();
  assert.ok(arrived.distanceTravelled > 80);
  assert.ok(
    Math.hypot(
      arrived.x - arrived.target.xy[0],
      arrived.z - arrived.target.xy[1],
    ) < 5,
  );
  await page.keyboard.press("KeyE");
  await page.waitForTimeout(150);
  const paid = await state();
  assert.equal(paid.phase, "paid");
  assert.equal(paid.save.trips, 1);
  assert.equal(paid.save.earnings, paid.fare);
  await page.keyboard.press("KeyE");
  await page.keyboard.press("KeyE");
  assert.deepEqual((await state()).save, paid.save);
  await page.screenshot({ path: `${out}/fare.png` });
  await page.waitForFunction(() => window.polamChennai.phase === "pickup");
  await page.keyboard.press("KeyE");
  await page.waitForTimeout(150);
  const nextRide = await state();
  assert.equal(nextRide.phase, "riding");
  assert.notDeepEqual(nextRide.target.xy, paid.target.xy);
  assert.deepEqual(nextRide.save, paid.save);
  console.log("PAID AND NEXT RIDE", paid.save, nextRide.target.name);
  // Real simultaneous touch input, then pointer cancellation and focus recovery.
  await page.setViewportSize({ width: 390, height: 844 });
  await page.waitForFunction(
    () =>
      document.querySelector("#view canvas").style.width === innerWidth + "px",
  );
  assert.ok(
    await page.evaluate(
      () => document.documentElement.scrollWidth <= innerWidth,
    ),
  );
  const left = await page.locator('[data-key="left"]').boundingBox(),
    go = await page.locator('[data-key="forward"]').boundingBox();
  const cdp = await context.newCDPSession(page);
  await cdp.send("Emulation.setTouchEmulationEnabled", {
    enabled: true,
    maxTouchPoints: 5,
  });
  const before = await state();
  await cdp.send("Input.dispatchTouchEvent", {
    type: "touchStart",
    touchPoints: [
      { x: left.x + left.width / 2, y: left.y + left.height / 2, id: 1 },
      { x: go.x + go.width / 2, y: go.y + go.height / 2, id: 2 },
    ],
  });
  await page.waitForTimeout(500);
  const touching = await state();
  assert.equal(touching.pointers, 2);
  assert.ok(touching.speed > 0);
  assert.notEqual(touching.yaw, before.yaw);
  await cdp.send("Input.dispatchTouchEvent", {
    type: "touchCancel",
    touchPoints: [],
  });
  assert.equal((await state()).pointers, 0);
  await brake();
  await page.screenshot({ path: `${out}/mobile.png` });
  await keys(["KeyW"]);
  await page.evaluate(() => window.dispatchEvent(new Event("blur")));
  assert.equal((await state()).paused, true);
  assert.equal((await state()).held.length, 0);
  await keys([]);
  await page.locator("#resume").click();
  await page.evaluate(() => {
    Object.defineProperty(document, "hidden", {
      configurable: true,
      get: () => true,
    });
    document.dispatchEvent(new Event("visibilitychange"));
  });
  const hidden = await state();
  await page.waitForTimeout(150);
  assert.equal((await state()).x, hidden.x);
  assert.equal(hidden.paused, true);
  await page.evaluate(() => {
    delete document.hidden;
    document.dispatchEvent(new Event("visibilitychange"));
  });
  await page.locator("#resume").click();
  await page.selectOption("#quality", "medium");
  await page.waitForTimeout(700);
  await page.reload();
  await page.waitForFunction(
    () => window.polamChennai,
    {},
    { timeout: 120000 },
  );
  const reloaded = await state();
  assert.deepEqual(reloaded.save, paid.save);
  assert.equal(reloaded.phase, "pickup");
  assert.equal(reloaded.quality, "medium");
  assert.deepEqual(reloaded.errors, []);
  assert.deepEqual(errors, []);
  const bad = await browser.newContext();
  await bad.addInitScript(() => {
    localStorage.setItem("polam-chennai-save-v1", "{corrupt");
  });
  const badPage = await bad.newPage();
  await badPage.goto("http://127.0.0.1:5175/auto.html");
  await badPage.waitForFunction(
    () => window.polamChennai,
    {},
    { timeout: 120000 },
  );
  assert.deepEqual(await badPage.evaluate(() => window.polamChennai.save), {
    earnings: 0,
    trips: 0,
  });
  await bad.close();
  const unavailable = await browser.newContext();
  await unavailable.addInitScript(() => {
    Storage.prototype.getItem = () => {
      throw Error("Storage unavailable");
    };
    Storage.prototype.setItem = () => {
      throw Error("Storage unavailable");
    };
  });
  const unavailablePage = await unavailable.newPage();
  await unavailablePage.goto("http://127.0.0.1:5175/auto.html");
  await unavailablePage.waitForFunction(
    () => window.polamChennai,
    {},
    { timeout: 120000 },
  );
  assert.deepEqual(
    await unavailablePage.evaluate(() => window.polamChennai.save),
    { earnings: 0, trips: 0 },
  );
  await unavailable.close();
  await page.goto("http://127.0.0.1:5175/");
  await page.waitForFunction(() => window.polam);
  assert.ok(await page.evaluate(() => window.polam.drawCalls > 0));
  await page.goto("http://127.0.0.1:5175/world.html");
  await page.waitForFunction(() => window.atlas);
  assert.equal(
    await page.locator(".play-link").getAttribute("href"),
    "/play.html",
  );
  assert.ok(await page.evaluate(() => window.atlas.stats().resident > 0));
  fs.writeFileSync(
    `${out}/report.json`,
    JSON.stringify(
      {
        method:
          "Production /auto.html. Actual keyboard inputs for pickup and full 94 m introductory source-road ride; no teleport, position mutation or test-only movement controls. Read-only telemetry guides the test driver. Subsequent ride assignment checked; later rides not exhaustively driven. Actual simultaneous CDP touch input; synthetic blur/visibility handlers. Cloud Chromium ANGLE SwiftShader, not hardware/phone performance.",
        initial,
        boarded,
        arrived,
        paid,
        nextRide,
        reloaded,
        samples,
        touch: {
          pointers: touching.pointers,
          speed: touching.speed,
          yawChanged: true,
          cancelCleared: true,
        },
        storage: { reload: true, corrupt: true, unavailable: true },
        legacyAndExplorer: true,
        errors,
      },
      null,
      2,
    ),
  );
  console.log("CHENNAI GAMEPLAY BROWSER PASS");
} finally {
  await browser.close();
}
