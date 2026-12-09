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
const context = await browser.newContext({
    viewport: { width: 1280, height: 900 },
  }),
  page = await context.newPage(),
  errors = [];
function watch(p) {
  p.on("pageerror", (e) => errors.push(e.message));
  p.on("console", (m) => {
    if (m.type() === "error") errors.push(m.text());
  });
}
watch(page);
context.on("page", watch);
try {
  await page.goto("http://127.0.0.1:5175/world.html");
  await page.waitForFunction(() => window.atlas, {}, { timeout: 120000 });
  await page.locator("details").evaluate((e) => (e.open = true));
  const popup = context.waitForEvent("page");
  await page.getByRole("link", { name: "Road connectivity review ↗" }).click();
  const review = await popup;
  await review.waitForLoadState();
  await review
    .getByRole("link", {
      name: "Later history review: component 14 and two tunnel endpoints",
    })
    .click();
  await review.waitForLoadState();
  await review.waitForFunction(
    () =>
      [...document.images].length === 3 &&
      [...document.images].every((i) => i.complete && i.naturalWidth === 768),
  );
  assert.match(await review.title(), /topology source review/);
  assert.equal(await review.evaluate(() => document.characterSet), "UTF-8");
  const report = await review.evaluate(
    async () => await (await fetch("report.json")).json(),
  );
  assert.equal(report.cases.length, 3);
  assert.ok(
    report.cases.every(
      (c) =>
        c.source_geometry_modified === false &&
        c.source_nodes_and_coordinates_match_current,
    ),
  );
  await review.screenshot({
    path: "data/chennai/validation/topology-review/browser-desktop.png",
  });
  await review.setViewportSize({ width: 390, height: 844 });
  await review.screenshot({
    path: "data/chennai/validation/topology-review/browser-mobile.png",
  });
  assert.equal(
    await review.evaluate(
      () => document.documentElement.scrollWidth <= innerWidth,
    ),
    true,
  );
  const encodings = [];
  for (const url of [
    "/world/coverage.html",
    "/world/road-review/",
    "/world/museum-study/",
    "/world/senate-study/",
  ]) {
    await review.goto("http://127.0.0.1:5175" + url);
    const encoding = await review.evaluate(() => document.characterSet);
    assert.equal(encoding, "UTF-8");
    encodings.push({ url, encoding });
  }
  assert.deepEqual(errors, []);
  fs.writeFileSync(
    "data/chennai/validation/topology-review/browser.json",
    JSON.stringify(
      {
        date: new Date().toISOString(),
        method:
          "Production explorer → actual source-review link → later topology review. Three decoded 768px images, JSON report assertions and 390px no-horizontal-overflow check. Browser source-gallery check, not a new 3D geographic acceptance run.",
        cases: report.cases.map((c) => c.id),
        encodings,
        errors,
      },
      null,
      2,
    ),
  );
  console.log("TOPOLOGY GALLERY PASS");
} finally {
  await browser.close();
}
