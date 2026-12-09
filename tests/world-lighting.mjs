import { chromium } from "playwright";
import fs from "node:fs";
const label = process.env.WORLD_LIGHTING_LABEL || "candidate";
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
const rows = [],
  errors = [];
try {
  for (const [name, id, zoom] of [
    ["museum", "w1126975451", 8],
    ["anna", "w27503357", 5],
  ])
    for (const quality of ["low", "medium"]) {
      const page = await browser.newPage({
        viewport: { width: 1280, height: 900 },
      });
      page.on("pageerror", (e) => errors.push(e.message));
      page.on("console", (m) => {
        if (m.type() === "error") errors.push(m.text());
      });
      await page.goto("http://127.0.0.1:5175/world.html");
      await page.waitForFunction(() => window.atlas, {}, { timeout: 120000 });
      await page.selectOption("#quality", quality);
      await page.selectOption("#landmark", id);
      await page.waitForFunction(
        () =>
          window.atlas.stats().pending === 0 &&
          window.atlas.stats().resident > 0,
      );
      await page.mouse.move(850, 450);
      for (let i = 0; i < zoom; i++) {
        await page.mouse.wheel(0, -300);
        await page.waitForTimeout(60);
      }
      await page.waitForTimeout(800);
      const before = await page.evaluate(() => window.atlas.stats());
      const timing = await page.evaluate(
        () =>
          new Promise((resolve) => {
            const values = [];
            let last;
            const tick = (t) => {
              if (last !== undefined) values.push(t - last);
              last = t;
              if (values.length < 40) requestAnimationFrame(tick);
              else {
                values.sort((a, b) => a - b);
                resolve({
                  frames: values.length,
                  mean: values.reduce((a, b) => a + b, 0) / values.length,
                  median: values[Math.floor(values.length / 2)],
                  p95: values[Math.floor(values.length * 0.95)],
                });
              }
            };
            requestAnimationFrame(tick);
          }),
      );
      const stats = await page.evaluate(() => window.atlas.stats());
      if (stats.errors.length || errors.length)
        throw Error(JSON.stringify({ errors, stats }));
      await page.screenshot({
        path: `data/chennai/validation/browser/lighting-${label}-${name}-${quality}.png`,
      });
      rows.push({ name, quality, timing, before, stats });
      console.log(
        label,
        name,
        quality,
        timing.mean,
        stats.drawCalls,
        stats.triangles,
      );
      await page.close();
    }
  fs.writeFileSync(
    `data/chennai/validation/lighting-${label}.json`,
    JSON.stringify(
      {
        date: new Date().toISOString(),
        renderer: "Cloud Chromium SwiftShader software WebGL",
        method:
          "Fresh context per view/preset; actual selector and identical wheel events; 40 rAF intervals after settling. Short diagnostic sample, not hardware/mobile or sustained FPS evidence.",
        rows,
        errors,
      },
      null,
      2,
    ),
  );
} finally {
  await browser.close();
}
