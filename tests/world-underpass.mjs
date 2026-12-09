import { chromium } from "playwright";
import fs from "node:fs";
import proj4 from "proj4";
const dir =
  process.env.WORLD_RIBBON_ROOT ||
  "data/chennai/experiments/ribbon-elevations/constrained";
const manifest = JSON.parse(fs.readFileSync(`${dir}/manifest.json`, "utf8"));
const source = JSON.parse(
  fs.readFileSync(
    process.env.WORLD_UNDERPASS_REFERENCE ?? "data/chennai/references/clearance/clearance-06.json",
    "utf8",
  ),
);
const lonlat = proj4(
  "+proj=utm +zone=44 +datum=WGS84 +units=m +no_defs",
  "EPSG:4326",
  source.xy,
);
const label = process.env.WORLD_UNDERPASS_LABEL || "before-terrain";
const out = process.env.WORLD_UNDERPASS_REPORT_ROOT ?? "data/chennai/validation";
fs.mkdirSync(`${out}/browser`, { recursive: true });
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
const page = await browser.newPage({ viewport: { width: 1280, height: 900 } }),
  errors = [];
page.on("pageerror", (e) => errors.push(e.message));
page.on("console", (m) => {
  if (m.type() === "error") errors.push(m.text());
});
await page.route("**/world/manifest.json", (r) =>
  r.fulfill({
    contentType: "application/json",
    body: JSON.stringify(manifest),
  }),
);
await page.route(/\/world\/utm44-[\d-]+\.json(?:\.gz)?$/, (r) => {
  const file = new URL(r.request().url()).pathname.split("/").at(-1);
  return r.fulfill({path: `${dir}/${file}`, contentType: file.endsWith(".gz") ? "application/octet-stream" : "application/json"});
});
try {
  await page.goto("http://127.0.0.1:5175/world.html");
  await page.waitForFunction(() => window.atlas, {}, { timeout: 120000 });
  await page.evaluate((ll) => window.atlas.visit(...ll), lonlat);
  await page.waitForFunction(
    () =>
      window.atlas.stats().pending === 0 && window.atlas.stats().resident > 0,
  );
  await page.evaluate(() => {
    document.querySelector(".coverage").textContent =
      "EXPERIMENT · SOURCE ROAD / TERRAIN REVIEW";
  });
  await page.mouse.move(850, 450);
  for (let i = 0; i < 10; i++) {
    await page.mouse.wheel(0, -300);
    await page.waitForTimeout(60);
  }
  await page.waitForTimeout(1000);
  await page.screenshot({
    path: `${out}/browser/underpass-${label}.png`,
  });
  const stats = await page.evaluate(() => window.atlas.stats());
  if (stats.cameraPosition[1] < 100 || stats.cameraPosition[1] > 300)
    throw Error("Inspection camera zoom outside the documented range");
  // Mobile-size inspection of the same inferred data, followed by focus recovery.
  await page.setViewportSize({ width: 390, height: 844 });
  const cdp = await page.context().newCDPSession(page);
  await cdp.send("Emulation.setTouchEmulationEnabled", {
    enabled: true,
    maxTouchPoints: 5,
  });
  const touchBefore = await page.evaluate(
    () => window.atlas.stats().cameraPosition,
  );
  await cdp.send("Input.dispatchTouchEvent", {
    type: "touchStart",
    touchPoints: [{ x: 250, y: 450, id: 1 }],
  });
  await cdp.send("Input.dispatchTouchEvent", {
    type: "touchMove",
    touchPoints: [{ x: 310, y: 480, id: 1 }],
  });
  await cdp.send("Input.dispatchTouchEvent", {
    type: "touchEnd",
    touchPoints: [],
  });
  await page.waitForTimeout(300);
  const touchAfter = await page.evaluate(
    () => window.atlas.stats().cameraPosition,
  );
  if (JSON.stringify(touchBefore) === JSON.stringify(touchAfter))
    throw Error("Terrain viewport touch orbit did not move");
  await page.screenshot({
    path: `${out}/browser/underpass-${label}-mobile.png`,
  });
  await page.setViewportSize({ width: 1280, height: 900 });
  await page.selectOption("#mode", "fly");
  await page.keyboard.down("KeyW");
  await page.waitForTimeout(150);
  await page.evaluate(() => window.dispatchEvent(new Event("blur")));
  const stopped = await page.evaluate(() => window.atlas.stats());
  if (stopped.heldKeys.length) throw Error("Blur left keys held");
  await page.waitForTimeout(150);
  const recovered = await page.evaluate(() => window.atlas.stats());
  if (
    Math.hypot(
      ...recovered.cameraPosition.map((v, i) => v - stopped.cameraPosition[i]),
    ) > 0.001
  )
    throw Error("Camera moved after blur");
  await page.keyboard.up("KeyW");
  if (errors.length || recovered.errors.length)
    throw Error(JSON.stringify({ errors, recovered }));
  await page.evaluate(() => {Object.defineProperty(document, "hidden", {configurable: true, get: () => true}); document.dispatchEvent(new Event("visibilitychange"));});
  const hidden = await page.evaluate(() => window.atlas.stats());
  await page.waitForTimeout(200);
  const held = await page.evaluate(() => window.atlas.stats());
  if (!hidden.paused || hidden.frames !== held.frames) throw Error("Synthetic hidden-tab event did not pause rendering");
  await page.evaluate(() => {delete document.hidden; document.dispatchEvent(new Event("visibilitychange"));});
  await page.waitForTimeout(200);
  const resumed = await page.evaluate(() => window.atlas.stats());
  if (resumed.paused || resumed.frames <= held.frames) throw Error("Visibility recovery failed");
  const controls = {
    touchOrbit: true,
    viewport: [390, 844],
    resizeRecovered: true,
    blurClearedKeys: true,
    syntheticVisibilityPauseAndRecovery: true,
    method:
      "CDP touch events and synthetic window blur; software WebGL, not physical mobile performance",
  };
  fs.writeFileSync(
    `${out}/underpass-${label}.json`,
    JSON.stringify(
      {
        date: new Date().toISOString(),
        source_xy: source.xy,
        lonlat,
        method:
          "Explicit inspection-camera visit to source crossing, then wheel zoom; no vehicle/driving claim. Experimental data route override.",
        renderer: "Cloud Chromium SwiftShader",
        stats,
        controls,
        errors,
      },
      null,
      2,
    ),
  );
  console.log("Underpass inspection captured", label);
} finally {
  await browser.close();
}
