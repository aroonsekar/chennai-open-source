import { chromium } from "playwright";
import fs from "node:fs";
import assert from "node:assert/strict";
const out = "data/chennai/roads/browser";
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
    viewport: { width: 1440, height: 900 },
  }),
  page = await context.newPage(),
  errors = [],
  samples = [];
page.on("pageerror", (e) => errors.push(e.message));
page.on("console", (m) => {
  if (m.type() === "error") errors.push(m.text());
});
const state = () => page.evaluate(() => window.roadStudy);
async function photo(name) {
  await page.waitForTimeout(400);
  await page.screenshot({ path: `${out}/${name}.png` });
}
async function measure(label) {
  const perf = await page.evaluate(async () => {
    const ts = [];
    let last = 0;
    await new Promise((resolve) => {
      function tick(t) {
        if (last) ts.push(t - last);
        last = t;
        if (ts.length < 60) requestAnimationFrame(tick);
        else resolve();
      }
      requestAnimationFrame(tick);
    });
    const mean = ts.reduce((a, b) => a + b, 0) / ts.length;
    return {
      meanFrameMs: mean,
      p95FrameMs: [...ts].sort((a, b) => a - b)[56],
      fps: 1000 / mean,
      heap: performance.memory?.usedJSHeapSize ?? null,
    };
  });
  samples.push({ label, ...perf, state: await state() });
}
async function site(kind) {
  const options = await page
    .locator("#site option")
    .evaluateAll((os) =>
      os.map((o) => ({ value: o.value, text: o.textContent })),
    );
  const choice = options.find((o) => o.text.endsWith(kind));
  assert.ok(choice);
  await page.selectOption("#site", choice.value);
  await page.waitForFunction(
    (value) =>
      window.roadStudy.ready && document.querySelector("#site").value === value,
    choice.value,
    { timeout: 120000 },
  );
}
try {
  const start = Date.now();
  await page.goto("http://127.0.0.1:5175/roads.html");
  await page.waitForFunction(
    () => window.roadStudy?.ready,
    {},
    { timeout: 120000 },
  );
  const loadMs = Date.now() - start;
  assert.ok((await state()).stats.signals > 0);
  assert.ok((await state()).stats.crossings > 0);
  await page.locator("#details").uncheck();
  await photo("junction-before");
  await measure("junction-before");
  await page.locator("#details").check();
  await photo("junction-after");
  await measure("junction-after");
  await page.locator('[data-view="top"]').click();
  await photo("junction-overhead");
  await page.locator('[data-view="close"]').click();
  await photo("signal-close");
  await site("divider");
  await page.locator('[data-view="street"]').click();
  assert.ok((await state()).stats.medians > 0);
  await photo("median-street");
  await page.locator('[data-view="close"]').click();
  await photo("median-close");
  await measure("median-close");
  await site("surface wear");
  await photo("surface-close");
  // Actual pointer orbit, then touch drag after responsive resize. No world state mutation.
  await page.mouse.move(850, 400);
  await page.mouse.down();
  await page.mouse.move(1030, 430, { steps: 8 });
  await page.mouse.up();
  await photo("surface-orbit");
  await page.setViewportSize({ width: 390, height: 844 });
  await page.waitForFunction(() => document.documentElement.scrollWidth <= innerWidth);
  await site("signals");
  await page.locator('[data-view="street"]').click();
  const cdp = await context.newCDPSession(page);
  await cdp.send("Emulation.setTouchEmulationEnabled", {
    enabled: true,
    maxTouchPoints: 5,
  });
  await cdp.send("Input.dispatchTouchEvent", {
    type: "touchStart",
    touchPoints: [{ x: 195, y: 250, id: 1 }],
  });
  await cdp.send("Input.dispatchTouchEvent", {
    type: "touchMove",
    touchPoints: [{ x: 245, y: 280, id: 1 }],
  });
  await cdp.send("Input.dispatchTouchEvent", {
    type: "touchCancel",
    touchPoints: [],
  });
  await photo("mobile");
  await measure("mobile");
  await page.locator("#details").uncheck();
  assert.equal((await state()).enabled, false);
  await page.locator("#details").check();
  assert.equal((await state()).enabled, true);
  await page.reload();
  await page.waitForFunction(
    () => window.roadStudy?.ready,
    {},
    { timeout: 120000 },
  );
  assert.deepEqual((await state()).errors, []);
  assert.deepEqual((await state()).warnings, []);
  assert.deepEqual(errors, []);
  const result = {
    method:
      "Production Chromium, SwiftShader software WebGL. Same camera for before/after; near details hidden for before, metadata remains loaded. 60 rAF samples per view. Actual mouse orbit and CDP touch drag/cancel, responsive resize, controls and reload. Not physical GPU results.",
    loadMs,
    samples,
    errors,
  };
  fs.writeFileSync(`${out}/report.json`, JSON.stringify(result, null, 2));
  console.log(
    "ROAD BROWSER PASS",
    samples.map((s) => ({
      label: s.label,
      fps: s.fps,
      drawCalls: s.state.drawCalls,
      triangles: s.state.triangles,
    })),
    { loadMs, errors },
  );
} catch (e) {
  await photo("failure");
  throw e;
} finally {
  await browser.close();
}
