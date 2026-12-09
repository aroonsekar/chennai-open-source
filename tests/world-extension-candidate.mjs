// Test-only HTTP substitution exercises the unchanged production renderer with
// isolated candidate payloads. It is not a public-world promotion or driving test.
import { chromium } from "playwright";
import fs from "node:fs";
import assert from "node:assert/strict";
const root = "data/chennai/experiments/south-01";
const dataRoot = process.env.WORLD_EXTENSION_DATA_ROOT ?? `${root}/world`;
const validationRoot =
  process.env.WORLD_EXTENSION_VALIDATION_ROOT ?? `${root}/validation`;
const candidate = JSON.parse(fs.readFileSync(`${dataRoot}/manifest.json`));
const core = JSON.parse(fs.readFileSync("public/world/manifest.json"));
const ids = new Set(candidate.sectors.map((s) => s.id));
const combined = {
  ...core,
  default: candidate.default,
  sectors: [
    ...core.sectors.filter((s) => !ids.has(s.id)),
    ...candidate.sectors,
  ],
};
const out =
  process.env.WORLD_EXTENSION_REPORT_ROOT ??
  "data/chennai/expansion/south-01/candidate";
fs.mkdirSync(out, { recursive: true });
const browser = await chromium.launch({
  executablePath: "/usr/bin/chromium",
  args: [
    "--no-sandbox",
    "--enable-unsafe-swiftshader",
    "--use-gl=angle",
    "--use-angle=swiftshader",
  ],
});
const page = await browser.newPage({ viewport: { width: 1280, height: 900 } });
const errors = [];
page.on("pageerror", (e) => errors.push(e.message));
page.on("console", (m) => {
  if (m.type() === "error") errors.push(m.text());
});
try {
  await page.route("**/world/manifest.json", (route) =>
    route.fulfill({ json: combined }),
  );
  await page.route(/\/world\/utm44-[\d-]+\.json(?:\.gz)?$/, async (route) => {
    const file = new URL(route.request().url()).pathname.split("/").at(-1);
    const id = file.replace(/\.json(?:\.gz)?$/, "");
    if (ids.has(id))
      await route.fulfill({
        path: `${dataRoot}/${file}`,
        contentType: file.endsWith(".gz")
          ? "application/octet-stream"
          : "application/json",
      });
    else await route.continue();
  });
  await page.goto("http://127.0.0.1:5175/world.html");
  await page.waitForFunction(() => window.atlas, {}, { timeout: 120000 });
  await page.waitForFunction(
    () => window.atlas.stats().resident > 0,
    {},
    { timeout: 120000 },
  );
  const startup = await page.evaluate(() => window.atlas.stats());
  assert.equal(
    await page.evaluate(() => window.atlas.manifest.sectors.length),
    combined.sectors.length,
  );
  assert.deepEqual(startup.errors, []);
  assert.ok(startup.triangles > 0);
  await page.screenshot({ path: `${out}/oblique-low.png` });
  await page.selectOption("#quality", "medium");
  await page.waitForTimeout(1200);
  const frameMs = await page.evaluate(async () => {
    const times = [];
    let last = performance.now();
    for (let i = 0; i < 40; i++) {
      await new Promise(requestAnimationFrame);
      const t = performance.now();
      times.push(t - last);
      last = t;
    }
    return times;
  });
  const medium = await page.evaluate(() => window.atlas.stats());
  await page.screenshot({ path: `${out}/oblique-medium.png` });
  await page.selectOption("#mode", "fly");
  await page.locator("#canvas canvas").click({ position: { x: 1000, y: 450 } });
  const before = await page.evaluate(() => window.atlas.stats().cameraPosition);
  await page.keyboard.down("KeyW");
  await page.waitForTimeout(600);
  await page.keyboard.up("KeyW");
  const after = await page.evaluate(() => window.atlas.stats().cameraPosition);
  assert.notDeepEqual(before, after);
  await page.evaluate(() => window.dispatchEvent(new Event("blur")));
  assert.deepEqual(
    await page.evaluate(() => window.atlas.stats().heldKeys),
    [],
  );
  await page.setViewportSize({ width: 768, height: 768 });
  const captures = [];
  for (const sector of candidate.sectors) {
    await page.evaluate(
      async (id) => window.atlas.focusSector(id, true),
      sector.id,
    );
    const stats = await page.evaluate(() => window.atlas.stats());
    assert.deepEqual(stats.errors, []);
    assert.equal(stats.resident, 1);
    assert.ok(stats.triangles > 0);
    const folder = `${validationRoot}/${sector.id}`;
    fs.writeFileSync(
      `${folder}/performance.json`,
      JSON.stringify(stats, null, 2),
    );
    fs.writeFileSync(
      `${folder}/generated.png`,
      Buffer.from(
        (await page.evaluate(() => window.atlas.screenshot())).split(",")[1],
        "base64",
      ),
    );
    captures.push({
      id: sector.id,
      drawCalls: stats.drawCalls,
      triangles: stats.triangles,
    });
    if (captures.length % 10 === 0)
      console.log("Candidate captures", captures.length);
  }
  assert.deepEqual(errors, []);
  fs.writeFileSync(
    `${out}/browser.json`,
    JSON.stringify(
      {
        date: new Date().toISOString(),
        renderer:
          "Chromium SwiftShader; production app with test-only candidate HTTP substitution",
        candidate_cells: candidate.sectors.length,
        combined_world_cells: combined.sectors.length,
        startup,
        medium,
        frame_ms: frameMs,
        mean_frame_ms: frameMs.reduce((a, b) => a + b, 0) / frameMs.length,
        keyboard: { before, after, blur_cleared: true },
        captures,
        errors,
        note:
          (process.env.WORLD_EXTENSION_LABEL ??
            "Nominal-height source-fidelity candidate") +
          "; no public promotion, physical GPU/mobile measurement, or gameplay driving proof.",
      },
      null,
      2,
    ),
  );
  console.log("Candidate rendering complete", captures.length);
} finally {
  await browser.close();
}
