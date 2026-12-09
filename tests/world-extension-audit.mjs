import { chromium } from "playwright";
import assert from "node:assert/strict";
import fs from "node:fs";
const root = "data/chennai/validation/browser/south-01/audit-gallery";
fs.mkdirSync(root,{recursive:true});
const metrics = JSON.parse(fs.readFileSync("data/chennai/expansion/south-01/audit/metrics.json"));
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
});
const errors = [];
context.on("page", (p) => {
  p.on("pageerror", (e) => errors.push(e.message));
  p.on("console", (m) => {
    if (m.type() === "error") errors.push(m.text());
  });
});
try {
  const page = await context.newPage();
  await page.goto("http://127.0.0.1:5175/world.html");
  await page.waitForFunction(() => window.atlas, {}, { timeout: 120000 });
  assert.equal(
    await page.evaluate(() => window.atlas.manifest.sectors.length),
    153,
    "Accepted integration must expose153 cells",
  );
  await page.locator("details").evaluate((e) => (e.open = true));
  const next = context.waitForEvent("page");
  await page
    .getByRole("link", { name: "Southern extension source audit ↗" })
    .click();
  const gallery = await next;
  await gallery.waitForLoadState();
  assert.equal(await gallery.evaluate(() => document.characterSet), "UTF-8");
  assert.match(await gallery.locator("body").innerText(), /not reconstructed/);
  assert.equal(
    await gallery.locator("article").count(),
    metrics.candidate_sector_count,
  );
  // Decode every lazy reference, including cells below the visible viewport.
  const images = await gallery.locator("img").evaluateAll(async (images) =>
    Promise.all(
      images.map(async (image) => {
        image.loading = "eager";
        await image.decode();
        return [image.naturalWidth, image.naturalHeight];
      }),
    ),
  );
  assert.deepEqual(images[0], [1024, 1024]);
  assert.ok(images.slice(1).every(([w, h]) => w === 768 && h === 768));
  await gallery.screenshot({ path: `${root}/browser-desktop.png` });
  await gallery.setViewportSize({ width: 390, height: 844 });
  assert.ok(
    await gallery.evaluate(
      () => document.documentElement.scrollWidth <= innerWidth,
    ),
    "No mobile horizontal overflow",
  );
  await gallery.screenshot({ path: `${root}/browser-mobile.png` });
  await gallery.getByRole("link", { name: "Explorer", exact: true }).click();
  await gallery.waitForFunction(() => window.atlas, {}, { timeout: 120000 });
  assert.equal(
    await gallery.evaluate(() => window.atlas.manifest.sectors.length),
    153,
  );
  assert.deepEqual(errors, []);
  const report = {
    checked_utc: new Date().toISOString(),
    browser: "Chromium headless, SwiftShader",
    desktop: [1280, 900],
    mobile_viewport: [390, 844],
    reference_images_decoded: images.length,
    current_world_sectors: 153,
    console_errors: errors,
    scope:
      "Production WebGL explorer links to source-only gallery; all images decode; UTF-8; mobile layout; returns to explorer. No candidate 3D rendering or physical mobile test.",
  };
  fs.writeFileSync(`${root}/browser.json`, JSON.stringify(report, null, 2));
  console.log(report);
} finally {
  await browser.close();
}
