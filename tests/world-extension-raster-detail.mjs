import { chromium } from "playwright";
import fs from "node:fs";
import assert from "node:assert/strict";
const root = "data/chennai/experiments/south-01",
  id = process.env.WORLD_DETAIL_SECTOR ?? "utm44-209-709";
const dataRoot = process.env.WORLD_EXTENSION_DATA_ROOT ?? `${root}/world`;
const detailRoot =
  process.env.WORLD_EXTENSION_DETAIL_ROOT ?? `${root}/validation-detail`;
const browser = await chromium.launch({
  executablePath: "/usr/bin/chromium",
  args: [
    "--no-sandbox",
    "--enable-unsafe-swiftshader",
    "--use-gl=angle",
    "--use-angle=swiftshader",
  ],
});
const page = await browser.newPage({ viewport: { width: 3072, height: 3072 } }),
  errors = [];
page.on("pageerror", (e) => errors.push(e.message));
try {
  const manifest = JSON.parse(fs.readFileSync(`${dataRoot}/manifest.json`));
  await page.route("**/world/manifest.json", (r) =>
    r.fulfill({ json: manifest }),
  );
  await page.route(/\/world\/utm44-[\d-]+\.json(?:\.gz)?$/, (r) => {
    const file = new URL(r.request().url()).pathname.split("/").at(-1);
    return r.fulfill({
      path: `${dataRoot}/${file}`,
      contentType: file.endsWith(".gz")
        ? "application/octet-stream"
        : "application/json",
    });
  });
  await page.goto("http://127.0.0.1:5175/world.html");
  await page.waitForFunction(() => window.atlas, {}, { timeout: 120000 });
  await page.evaluate(async (id) => window.atlas.focusSector(id, true), id);
  const stats = await page.evaluate(() => window.atlas.stats());
  assert.deepEqual(stats.errors, []);
  assert.deepEqual(errors, []);
  const folder = `${detailRoot}/${id}`;
  fs.mkdirSync(folder, { recursive: true });
  fs.writeFileSync(
    `${folder}/generated.png`,
    Buffer.from(
      (await page.evaluate(() => window.atlas.screenshot())).split(",")[1],
      "base64",
    ),
  );
  fs.writeFileSync(
    `${folder}/capture.json`,
    JSON.stringify(
      {
        id,
        crs: "EPSG:32644",
        bounds: manifest.sectors.find(s => s.id === id).bounds,
        orientation: "north-up",
        raster_size: [3072, 3072],
        metres_per_pixel: 2000 / 3072,
        renderer:
          "Chromium SwiftShader; production renderer, isolated candidate substitution",
        errors,
        stats,
      },
      null,
      2,
    ),
  );
} finally {
  await browser.close();
}
