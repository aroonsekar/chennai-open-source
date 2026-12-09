import { chromium } from "playwright";
import fs from "node:fs";
const browser = await chromium.launch({
  executablePath: process.env.CHROMIUM_PATH || "/usr/bin/chromium",
  args: [
    "--no-sandbox",
    "--enable-unsafe-swiftshader",
    "--use-gl=angle",
    "--use-angle=swiftshader",
  ],
});
try {
  const page = await browser.newPage({
    viewport: { width: 1280, height: 800 },
  });
  const started = Date.now();
  await page.goto("http://127.0.0.1:5175/auto.html");
  await page.waitForFunction(
    () => window.polamChennai,
    {},
    { timeout: 120000 },
  );
  const initialReadyMs = Date.now() - started;
  const results = [];
  for (const quality of ["low", "medium"]) {
    await page.selectOption("#quality", quality);
    await page.waitForTimeout(1500);
    const sample = await page.evaluate(async () => {
      const times = [];
      let last = 0;
      await new Promise((resolve) => {
        const frame = (t) => {
          if (last) times.push(t - last);
          last = t;
          if (times.length < 120) requestAnimationFrame(frame);
          else resolve();
        };
        requestAnimationFrame(frame);
      });
      const sorted = [...times].sort((a, b) => a - b),
        mean = times.reduce((a, b) => a + b, 0) / times.length,
        s = window.polamChennai;
      return {
        frames: times.length,
        meanFrameMs: mean,
        p50FrameMs: sorted[60],
        p95FrameMs: sorted[114],
        meanFps: 1000 / mean,
        drawCalls: s.drawCalls,
        triangles: s.triangles,
        resident: s.resident,
        pending: s.pending,
        errors: s.errors,
        heapUsedBytes: performance.memory?.usedJSHeapSize ?? null,
      };
    });
    results.push({ quality, ...sample });
  }
  const resources = await page.evaluate(() =>
    performance
      .getEntriesByType("resource")
      .map((r) => ({
        path: new URL(r.name).pathname,
        transferBytes: r.transferSize,
        encodedBytes: r.encodedBodySize,
        durationMs: r.duration,
      })),
  );
  fs.writeFileSync(
    "data/chennai/gameplay/performance.json",
    JSON.stringify(
      {
        method:
          "120 rAF intervals per preset, stationary introductory road, 1280×800 Cloud Chromium ANGLE SwiftShader, one browser. This is software rendering, not physical phone/GPU performance. First-ready time includes navigation and initial sectors; later resource list includes medium preset expansion. GPU VRAM not measurable.",
        initialReadyMs,
        results,
        resources,
      },
      null,
      2,
    ),
  );
  console.log(JSON.stringify({ initialReadyMs, results }, null, 2));
} finally {
  await browser.close();
}
