import { chromium } from "playwright";
import fs from "node:fs";
import assert from "node:assert/strict";
import crypto from "node:crypto";
const out = "data/chennai/validation/inferred-south-01";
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
const page = await browser.newPage({ viewport: { width: 1280, height: 900 } });
const errors = [],
  requests = [];
page.on("pageerror", (e) => errors.push(e.message));
page.on("console", (m) => {
  if (m.type() === "error") errors.push(m.text());
});
page.on("request", (r) => {
  if (r.url().includes("/inferred/")) requests.push(r.url());
});
const stats = () => page.evaluate(() => window.atlas.stats());
async function settled() {
  await page.waitForFunction(
    () => window.atlas.stats().pending === 0,
    {},
    { timeout: 120000 },
  );
  await page.waitForTimeout(150);
}
async function sample() {
  const first = (await stats()).frames;
  await page.waitForFunction(
    (first) => window.atlas.stats().frames >= first + 40,
    first,
    { timeout: 120000 },
  );
  return stats();
}
try {
  await page.goto("http://127.0.0.1:5175/world.html");
  await page.waitForFunction(() => window.atlas, {}, { timeout: 120000 });
  await settled();
  assert.equal((await stats()).inferred.enabled, false);
  assert.equal(requests.length, 0);
  await page.locator("details").evaluate((e) => (e.open = true));
  await page.selectOption("#sector", "utm44-206-710");
  await settled();
  const center = (await stats()).viewCoordinate;
  const off = await sample();
  await page.screenshot({ path: `${out}/browser-off.png` });
  await page.check("#inferred");
  await page.waitForFunction(
    () => window.atlas.stats().inferred.visibleFragments > 0,
    {},
    { timeout: 120000 },
  );
  await settled();
  const on = await sample();
  assert.ok(on.inferred.visibleFragments > 100);
  assert.equal(on.inferred.warnings.length, 0);
  assert.ok(on.drawCalls > off.drawCalls);
  await page.screenshot({ path: `${out}/browser-on.png` });
  // Source-fidelity capture must be byte-identical with this optional UI toggle on/off.
  await page.setViewportSize({ width: 768, height: 768 });
  await page.evaluate(() => window.atlas.focusSector("utm44-206-710", true));
  await settled();
  assert.equal((await stats()).inferred.visibleFragments, 0);
  const enabledCapture = await page.evaluate(() => window.atlas.screenshot());
  await page.uncheck("#inferred");
  await settled();
  await page.evaluate(() => window.atlas.focusSector("utm44-206-710", true));
  const disabledCapture = await page.evaluate(() => window.atlas.screenshot());
  assert.equal(enabledCapture, disabledCapture);
  fs.writeFileSync(
    `${out}/source-flat.png`,
    Buffer.from(enabledCapture.split(",")[1], "base64"),
  );
  // Runtime opt-in, streaming/rebase and opt-out resource recovery on the real public payloads.
  await page.setViewportSize({ width: 1280, height: 900 });
  await page.evaluate(([lon, lat]) => window.atlas.visit(lon, lat), center);
  await settled();
  const baseline = await stats();
  await page.check("#inferred");
  await page.waitForFunction(
    () => window.atlas.stats().inferred.visibleFragments > 0,
  );
  await settled();
  const visits = [];
  for (const [lon, lat] of [
    [80.205, 12.87],
    [80.235, 12.88],
    [80.275, 13.074],
    [80.25, 12.895],
  ]) {
    await page.evaluate(
      ([lon, lat]) => window.atlas.visit(lon, lat),
      [lon, lat],
    );
    await settled();
    const s = await stats();
    assert.ok(s.inferred.cache <= 16);
    assert.equal(s.errors.length, 0);
    assert.equal(s.inferred.warnings.length, 0);
    visits.push(s);
  }
  await page.evaluate(([lon, lat]) => window.atlas.visit(lon, lat), center);
  await settled();
  await page.setViewportSize({ width: 390, height: 844 });
  await page.locator("#panel").evaluate((e) => e.classList.add("open"));
  await page.locator("#inferred").scrollIntoViewIfNeeded();
  assert.ok(
    await page.evaluate(
      () => document.documentElement.scrollWidth <= innerWidth,
    ),
  );
  await page.screenshot({ path: `${out}/browser-mobile.png` });
  await page.uncheck("#inferred");
  await settled();
  const recovered = await stats();
  assert.equal(recovered.inferred.visibleFragments, 0);
  assert.equal(recovered.inferred.cache, 0);
  assert.equal(recovered.inferred.enabled, false);
  assert.ok(recovered.geometries <= baseline.geometries + 2, {
    baseline: baseline.geometries,
    recovered: recovered.geometries,
  });
  // Reload starts with accepted OSM only; no saved inference state.
  const count = requests.length;
  await page.reload();
  await page.waitForFunction(() => window.atlas);
  await settled();
  assert.equal((await stats()).inferred.enabled, false);
  assert.equal(requests.length, count);
  assert.deepEqual(errors, []);
  const report = {
    date: new Date().toISOString(),
    browser: "Chromium ANGLE SwiftShader software WebGL",
    method:
      "Actual UI sector selection and checkbox opt-in/off. atlas.focusSector only for identical-source-capture check; atlas.visit for streaming visits, not evidence of keyboard travel. 40-frame Low-preset telemetry windows, not hardware benchmarks.",
    off,
    on,
    visits,
    baseline,
    recovered,
    source_capture_equal: true,
    source_capture_sha256: crypto
      .createHash("sha256")
      .update(enabledCapture)
      .digest("hex"),
    default_requests: 0,
    request_count: requests.length,
    mobile_viewport: [390, 844],
    errors,
  };
  fs.writeFileSync(`${out}/browser.json`, JSON.stringify(report, null, 2));
  console.log(
    "INFERRED PILOT PASS",
    JSON.stringify({
      fragments: on.inferred.visibleFragments,
      offMs: off.frameTimeMean,
      onMs: on.frameTimeMean,
      offCalls: off.drawCalls,
      onCalls: on.drawCalls,
      recovered: recovered.geometries,
    }),
  );
} finally {
  await browser.close();
}
