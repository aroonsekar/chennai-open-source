import { chromium } from "playwright";
import fs from "node:fs";
import assert from "node:assert/strict";
const browser = await chromium.launch({
  executablePath: "/usr/bin/chromium",
  args: [
    "--no-sandbox",
    "--enable-unsafe-swiftshader",
    "--use-gl=angle",
    "--use-angle=swiftshader",
  ],
});
const page = await browser.newPage({ viewport: { width: 1280, height: 900 } }),
  errors = [],
  cycles = [];
page.on("pageerror", (e) => errors.push(e.message));
page.on("console", (m) => {
  if (m.type() === "error") errors.push(m.text());
});
try {
  await page.goto("http://127.0.0.1:5175/world.html");
  await page.waitForFunction(() => window.atlas, {}, { timeout: 120000 });
  await page.selectOption("#landmark", "w1126975451");
  for (const quality of ["low", "medium", "high", "low", "high", "low"]) {
    await page.selectOption("#quality", quality);
    await page.waitForFunction(() => atlas.stats().pending === 0);
    await page.waitForTimeout(700);
    const s = await page.evaluate(() => atlas.stats());
    assert.deepEqual(s.errors, []);
    assert.equal(s.textures, quality === "low" ? 0 : 1);
    assert.equal(s.lighting.shadows, quality !== "low");
    cycles.push({ quality, stats: s });
  }
  const lows = cycles.filter((r) => r.quality === "low");
  assert.equal(lows[0].stats.geometries, lows[2].stats.geometries);
  await page.selectOption("#quality", "medium");
  await page.waitForFunction(() => atlas.stats().pending === 0);
  await page.locator("#canvas canvas").click({ position: { x: 900, y: 450 } });
  await page.keyboard.down("KeyW");
  await page.waitForTimeout(200);
  await page.evaluate(() => window.dispatchEvent(new Event("blur")));
  await page.keyboard.up("KeyW");
  assert.deepEqual(await page.evaluate(() => atlas.stats().heldKeys), []);
  await page.evaluate(() => {
    Object.defineProperty(document, "hidden", {
      configurable: true,
      get: () => true,
    });
    document.dispatchEvent(new Event("visibilitychange"));
  });
  const hidden = await page.evaluate(() => atlas.stats().frames);
  await page.waitForTimeout(200);
  assert.equal(await page.evaluate(() => atlas.stats().frames), hidden);
  await page.evaluate(() => {
    delete document.hidden;
    document.dispatchEvent(new Event("visibilitychange"));
  });
  await page.waitForFunction((f) => atlas.stats().frames > f, hidden);
  await page.setViewportSize({ width: 390, height: 844 });
  const cdp = await page.context().newCDPSession(page);
  await cdp.send("Emulation.setTouchEmulationEnabled", {
    enabled: true,
    maxTouchPoints: 5,
  });
  const before = await page.evaluate(() => atlas.stats().cameraPosition);
  await cdp.send("Input.dispatchTouchEvent", {
    type: "touchStart",
    touchPoints: [{ x: 220, y: 350, id: 1 }],
  });
  await cdp.send("Input.dispatchTouchEvent", {
    type: "touchMove",
    touchPoints: [{ x: 310, y: 400, id: 1 }],
  });
  await cdp.send("Input.dispatchTouchEvent", {
    type: "touchCancel",
    touchPoints: [],
  });
  await page.waitForTimeout(900);
  assert.notDeepEqual(
    await page.evaluate(() => atlas.stats().cameraPosition),
    before,
  );
  await page.screenshot({
    path: "data/chennai/validation/browser/lighting-mobile.png",
  });
  await page.locator("#toggle").click();
  await page.selectOption("#quality", "low");
  await page.waitForFunction(
    () => atlas.stats().textures === 0 && atlas.stats().pending === 0,
  );
  await page.screenshot({
    path: "data/chennai/validation/browser/lighting-mobile-controls.png",
  });
  await page.setViewportSize({ width: 1280, height: 900 });
  await page.waitForTimeout(300);
  const final = await page.evaluate(() => atlas.stats());
  assert.deepEqual(errors, []);
  assert.deepEqual(final.errors, []);
  fs.writeFileSync(
    "data/chennai/validation/lighting-controls.json",
    JSON.stringify(
      {
        date: new Date().toISOString(),
        method:
          "Production selectors, mouse/keyboard and CDP touch-cancel at 390×844, then desktop resize. Blur/document.hidden events are synthetic handler checks. SwiftShader, not physical mobile.",
        cycles,
        final,
        blurCleared: true,
        hiddenPaused: true,
        touchMoved: true,
        errors,
      },
      null,
      2,
    ),
  );
  console.log("LIGHTING CONTROLS PASS");
} finally {
  await browser.close();
}
