import { chromium } from "playwright";
import assert from "node:assert/strict";
import fs from "node:fs";
const profiles = process.env.WORLD_EXTENSION_GALLERY === "profiles";
const browser = await chromium.launch({
  executablePath: "/usr/bin/chromium",
  args: ["--no-sandbox"],
});
const page = await browser.newPage({ viewport: { width: 1280, height: 900 } }),
  errors = [];
page.on("pageerror", (e) => errors.push(e.message));
page.on("console", (m) => {
  if (m.type() === "error") errors.push(m.text());
});
try {
  await page.goto("http://127.0.0.1:5175/world/expansion/south-01/");
  await page
    .getByRole("link", {
      name: profiles
        ? "Continuous-profile checkpoint ↗"
        : "Isolated candidate comparisons (not promoted) ↗",
    })
    .click();
  assert.equal(await page.evaluate(() => document.characterSet), "UTF-8");
  assert.equal(await page.locator("article").count(), 45);
  assert.match(
    await page.locator("body").innerText(),
    profiles ? /accepted-world integration remains pending/ : /have NOT passed/,
  );
  const decoded = await page.locator("img").evaluateAll(async (images) =>
    Promise.all(
      images.map(async (image) => {
        image.loading = "eager";
        await image.decode();
        return [image.naturalWidth, image.naturalHeight];
      }),
    ),
  );
  assert.equal(decoded.length, 181);
  assert.ok(decoded.slice(1).every(([w, h]) => w === 768 && h === 768));
  const root = `data/chennai/expansion/south-01/${profiles ? "profiles" : "candidate"}`;
  await page.screenshot({ path: `${root}/gallery-desktop.png` });
  await page.setViewportSize({ width: 390, height: 844 });
  assert.ok(
    await page.evaluate(
      () => document.documentElement.scrollWidth <= innerWidth,
    ),
  );
  await page.screenshot({ path: `${root}/gallery-mobile.png` });
  const diagnostic = await page
    .getByRole("link", {
      name: profiles ? "Raster diagnosis" : "Diagnosis",
      exact: true,
    })
    .getAttribute("href");
  const metrics = await (
    await page.request.get(new URL(diagnostic, page.url()).href)
  ).json();
  assert.equal(metrics.coarse.unmatched_pixels, 8);
  assert.equal(metrics.detail.unmatched_pixels, 0);
  assert.equal(metrics.all_coarse_outlier_pixels_equal_blend, true);
  for (const label of ["3072 px reference", "3072 px render"]) {
    const href = await page
      .getByRole("link", { name: label, exact: true })
      .getAttribute("href");
    assert.ok((await page.request.get(new URL(href, page.url()).href)).ok());
  }
  assert.deepEqual(errors, []);
  fs.writeFileSync(
    `${root}/gallery-browser.json`,
    JSON.stringify(
      {
        date: new Date().toISOString(),
        gallery_cells: 45,
        images_decoded: 181,
        desktop: [1280, 900],
        mobile: [390, 844],
        diagnosed_raster_flag_retained: true,
        console_errors: errors,
      },
      null,
      2,
    ),
  );
  console.log("Candidate gallery passes desktop/mobile and all image links.");
} finally {
  await browser.close();
}
