import { chromium } from "playwright";
import fs from "node:fs";
const browser = await chromium.launch({
  executablePath: "/usr/bin/chromium",
  headless: true,
  args: [
    "--no-sandbox",
    "--enable-unsafe-swiftshader",
    "--use-gl=angle",
    "--use-angle=swiftshader",
  ],
});
const page = await browser.newPage({ viewport: { width: 1280, height: 900 } }),
  errors = [];
page.on("pageerror", (e) => errors.push(e.message));
page.on("console", (m) => {
  if (m.type() === "error") errors.push(m.text());
});
try {
  await page.goto("http://127.0.0.1:5175/world.html");
  await page.waitForFunction(() => window.atlas, {}, { timeout: 120000 });
  await page.selectOption("#quality", "medium");
  await page.selectOption("#landmark", "w28746263");
  await page.waitForFunction(
    () =>
      window.atlas.stats().pending === 0 && window.atlas.stats().resident > 0,
  );
  await page.mouse.move(850, 450);
  for (let i = 0; i < 7; i++) {
    await page.mouse.wheel(0, -300);
    await page.waitForTimeout(60);
  }
  await page.mouse.move(850, 500);
  await page.mouse.down();
  await page.mouse.move(850, 460, { steps: 8 });
  await page.mouse.up();
  await page.waitForTimeout(1000);
  const timing = await page.evaluate(
    () =>
      new Promise((resolve) => {
        const times = [];
        let previous;
        function tick(now) {
          if (previous !== undefined) times.push(now - previous);
          previous = now;
          if (times.length < 40) requestAnimationFrame(tick);
          else {
            times.sort((a, b) => a - b);
            resolve({
              frames: 40,
              mean: times.reduce((a, b) => a + b, 0) / 40,
              median: times[20],
              p95: times[38],
            });
          }
        }
        requestAnimationFrame(tick);
      }),
  );
  const stats = await page.evaluate(() => window.atlas.stats());
  if (errors.length || stats.errors.length)
    throw Error(JSON.stringify({ errors, stats }));
  await page.screenshot({
    path: "data/chennai/validation/browser/st-marys-study.png",
  });
  await page.setViewportSize({ width: 390, height: 844 });
  await page.waitForTimeout(300);
  await page.screenshot({
    path: "data/chennai/validation/browser/st-marys-mobile.png",
  });
  await page.setViewportSize({ width: 1280, height: 900 });
  await page.selectOption("#quality", "low");
  const cdp = await page.context().newCDPSession(page),
    cycles = [];
  for (let cycle = 0; cycle < 4; cycle++) {
    await page.locator('[data-place="mylapore"]').click();
    await page.waitForFunction(() => window.atlas.stats().pending === 0);
    await page.waitForTimeout(200);
    await page.selectOption("#landmark", "w28746263");
    await page.waitForFunction(() => window.atlas.stats().pending === 0);
    await page.waitForTimeout(200);
    await cdp.send("HeapProfiler.collectGarbage");
    const state = await page.evaluate(() => window.atlas.stats());
    if (state.resident > 4 || state.cache > 16 || state.errors.length)
      throw Error("St Mary’s Church streaming bounds failed");
    cycles.push(state);
  }
  if (cycles.some((c) => c.geometries !== cycles[0].geometries))
    throw Error("St Mary’s Church repeated-return geometries did not stabilize");
  fs.writeFileSync(
    "data/chennai/validation/browser/st-marys-report.json",
    JSON.stringify(
      {
        date: new Date().toISOString(),
        renderer: "Cloud Chromium SwiftShader",
        method:
          "Actual source landmark selector, Medium quality, wheel zoom and orbit drag; no data overrides. Mobile viewport screenshot is not physical-device performance.",
        timing,
        stats,
        cycles,
        cycleMethod:
          "Four actual Mylapore button / St Mary’s Church selector round trips on Low; forced CDP GC at each return. Resource-retention check, not normal-frame GC performance.",
        errors,
      },
      null,
      2,
    ),
  );
  console.log(
    "St Mary’s Church browser inspection captured",
    stats.drawCalls,
    stats.triangles,
  );
} finally {
  await browser.close();
}
