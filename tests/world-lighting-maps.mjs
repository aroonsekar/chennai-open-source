// Lighting must not alter the categorical geographic comparison renders.
import { chromium } from "playwright";
import fs from "node:fs";
import crypto from "node:crypto";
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
  errors = [],
  rows = [];
const hash = (b) => crypto.createHash("sha256").update(b).digest("hex");
page.on("pageerror", (e) => errors.push(e.message));
page.on("console", (m) => {
  if (m.type() === "error") errors.push(m.text());
});
try {
  await page.goto("http://127.0.0.1:5175/world.html");
  await page.waitForFunction(() => window.atlas, {}, { timeout: 120000 });
  await page.selectOption("#quality", "medium");
  await page.waitForTimeout(1200);
  for (const sector of await page.evaluate(() => atlas.manifest.sectors)) {
    if (
      process.env.WORLD_SECTORS &&
      !process.env.WORLD_SECTORS.split(",").includes(sector.id)
    )
      continue;
    await page.evaluate((id) => atlas.focusSector(id, true), sector.id);
    await page.evaluate(
      () =>
        new Promise((r) =>
          requestAnimationFrame(() => requestAnimationFrame(r)),
        ),
    );
    const stats = await page.evaluate(() => atlas.stats());
    assert.equal(stats.lighting.shadows, false);
    assert.equal(stats.textures, 0);
    assert.deepEqual(stats.errors, []);
    const png = Buffer.from(
      (await page.evaluate(() => atlas.screenshot())).split(",")[1],
      "base64",
    );
    const before = hash(
        fs.readFileSync(`data/chennai/validation/${sector.id}/generated.png`),
      ),
      after = hash(png);
    rows.push({ id: sector.id, before, after, identical: before === after });
    if (before !== after) {
      fs.mkdirSync("data/chennai/experiments/lighting", { recursive: true });
      fs.writeFileSync(
        `data/chennai/experiments/lighting/${sector.id}.png`,
        png,
      );
    }
    if (rows.length % 20 === 0) console.log("LIGHTING MAPS", rows.length);
  }
  assert.deepEqual(errors, []);
  fs.writeFileSync(
    `data/chennai/validation/${process.env.WORLD_HASH_REPORT || "lighting-maps"}.json`,
    JSON.stringify(
      {
        date: new Date().toISOString(),
        method:
          "Production WebGL recapture at original 768² / north-up 2 km bounds, after Medium shadow-enabled mode. SHA-256 compared with accepted pre-lighting PNG files.",
        identical: rows.filter((r) => r.identical).length,
        total: rows.length,
        rows,
        errors,
      },
      null,
      2,
    ),
  );
  console.log(
    "MAP HASHES",
    rows.filter((r) => r.identical).length,
    rows.length,
  );
  assert.ok(
    rows.every((r) => r.identical),
    "Flat reference images changed; investigate before accepting",
  );
} finally {
  await browser.close();
}
