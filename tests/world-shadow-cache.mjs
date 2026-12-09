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
const page = await browser.newPage({ viewport: { width: 768, height: 768 } }),
  errors = [];
page.on("pageerror", (e) => errors.push(e.message));
page.on("console", (m) => {
  if (m.type() === "error") errors.push(m.text());
});
try {
  await page.goto(
    "http://127.0.0.1:5173/tests/fixtures/lighting-inspection.html",
  );
  await page.waitForFunction(
    () => window.testLighting,
    {},
    { timeout: 120000 },
  );
  const result = await page.evaluate(() => {
    const { renderer, light, render, target, invalidate } = window.testLighting,
      gl = renderer.getContext();
    const pixels = () => {
      const p = new Uint8Array(768 * 768 * 4);
      gl.readPixels(0, 0, 768, 768, gl.RGBA, gl.UNSIGNED_BYTE, p);
      return p;
    };
    const low = pixels();
    light.setQuality("medium");
    render();
    const medium = pixels(),
      first = light.stats();
    render();
    const cached = pixels(),
      second = light.stats();
    let changed = 0,
      darkened = 0,
      cacheDifference = 0;
    for (let i = 0; i < low.length; i += 4) {
      const d =
        low[i] +
        low[i + 1] +
        low[i + 2] -
        medium[i] -
        medium[i + 1] -
        medium[i + 2];
      if (Math.abs(d) > 6) changed++;
      if (d > 6) darkened++;
      if (
        cached[i] !== medium[i] ||
        cached[i + 1] !== medium[i + 1] ||
        cached[i + 2] !== medium[i + 2]
      )
        cacheDifference++;
    }
    target.x += 10;
    render();
    const moved = light.stats();
    invalidate();
    render();
    const revised = light.stats();
    light.setQuality("high");
    render();
    const high = { ...light.stats(), textures: renderer.info.memory.textures };
    light.setQuality("low");
    target.x -= 10;
    render();
    const restored = pixels();
    let restoreDifference = 0;
    for (let i = 0; i < low.length; i++)
      if (low[i] !== restored[i]) restoreDifference++;
    return {
      changed,
      darkened,
      cacheDifference,
      restoreDifference,
      first,
      second,
      moved,
      revised,
      high,
      low: { ...light.stats(), textures: renderer.info.memory.textures },
    };
  });
  assert.ok(
    result.darkened > 1000,
    "Preset transition must produce visible shadows",
  );
  assert.equal(result.cacheDifference, 0);
  assert.equal(result.first.shadowUpdates, result.second.shadowUpdates);
  assert.ok(result.moved.shadowUpdates > result.second.shadowUpdates);
  assert.ok(result.revised.shadowUpdates > result.moved.shadowUpdates);
  assert.equal(result.high.shadowResolution, 2048);
  assert.equal(result.high.textures, 1);
  assert.equal(result.low.textures, 0);
  assert.equal(result.restoreDifference, 0);
  assert.deepEqual(errors, []);
  await page.evaluate(() => {
    testLighting.light.setQuality("medium");
    testLighting.render();
  });
  await page.screenshot({
    path: "data/chennai/validation/browser/lighting-cache-fixture.png",
  });
  fs.writeFileSync(
    "data/chennai/validation/lighting-cache.json",
    JSON.stringify(
      {
        date: new Date().toISOString(),
        method:
          "Actual WebGL pixels for a fixed source-sector view; diagnostic fixture switches only lighting. Not a navigation test. Cloud SwiftShader.",
        result,
        errors,
      },
      null,
      2,
    ),
  );
  console.log("SHADOW CACHE PASS", result);
} finally {
  await browser.close();
}
