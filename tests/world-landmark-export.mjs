import { chromium } from "playwright";
import fs from "node:fs";
import crypto from "node:crypto";
import assert from "node:assert/strict";
const sha = (data) => crypto.createHash("sha256").update(data).digest("hex");
const browser = await chromium.launch({
  executablePath: "/usr/bin/chromium",
  args: [
    "--no-sandbox",
    "--enable-unsafe-swiftshader",
    "--use-gl=angle",
    "--use-angle=swiftshader",
  ],
});
const root = "data/chennai/validation/landmark-index-export";
fs.mkdirSync(root, { recursive: true });
const errors = [],
  rows = [];
try {
  for (const [id, fixture, baseline] of [
    ["senate", "senate-inspection.html", "senate-house"],
    ["museum", "museum-inspection.html", "museum-theatre"],
  ]) {
    const page = await browser.newPage();
    page.on("pageerror", (e) => errors.push(e.message));
    await page.goto(`http://127.0.0.1:5173/tests/fixtures/${fixture}`);
    await page.waitForFunction(
      () => window.studyResult,
      {},
      { timeout: 120000 },
    );
    const result = await page.evaluate(() => window.studyResult);
    const png = Buffer.from(result.image.split(",")[1], "base64");
    const old = fs.readFileSync(
      `data/chennai/validation/${baseline}/generated.png`,
    );
    const exported = Object.values(result.meshes).reduce(
      (n, positions) => n + positions.length / 9,
      0,
    );
    assert.equal(
      exported,
      result.triangles,
      "Export must contain every actual rendered triangle",
    );
    assert.equal(
      sha(png),
      sha(old),
      "Lossless indexing must preserve the matched top-down image",
    );
    fs.writeFileSync(`${root}/${id}.png`, png);
    const folder = `data/chennai/experiments/landmark-index-export/${id}`;
    fs.mkdirSync(folder, { recursive: true });
    fs.writeFileSync(
      `${folder}/actual-mesh.json`,
      JSON.stringify(result.meshes),
    );
    rows.push({
      id,
      bounds: result.bounds,
      origin: result.origin,
      triangles: result.triangles,
      exported_triangles: exported,
      draw_calls: result.drawCalls,
      reference_png_sha256: sha(old),
      fresh_png_sha256: sha(png),
      matches_historical_image: true,
    });
    await page.close();
  }
  assert.deepEqual(errors, []);
  fs.writeFileSync(
    `${root}/browser.json`,
    JSON.stringify(
      {
        date: new Date().toISOString(),
        method:
          "Actual indexed Three.js meshes in Cloud Chromium ANGLE SwiftShader. Ordered expanded triangle exports and matched historical north-up image identities; no source geometry change.",
        rows,
        errors,
      },
      null,
      2,
    ),
  );
  console.log(
    "LANDMARK EXPORT PASS",
    rows.map((r) => [r.id, r.triangles]),
  );
} finally {
  await browser.close();
}
