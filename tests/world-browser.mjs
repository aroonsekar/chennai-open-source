import { chromium } from "playwright";
import fs from "node:fs";
import path from "node:path";
const browser = await chromium.launch({
  executablePath: process.env.CHROMIUM_PATH || "/usr/bin/chromium",
  headless: true,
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
await page.goto("http://127.0.0.1:5175/world.html");
await page.waitForFunction(() => window.atlas, {}, { timeout: 120000 });
await page.waitForTimeout(1500);
fs.mkdirSync("data/chennai/validation/browser", { recursive: true });
await page.screenshot({ path: "data/chennai/validation/browser/central.png" });
const startup = await page.evaluate(() => window.atlas.stats());
if (startup.errors.length || startup.resident === 0 || startup.triangles === 0)
  throw Error(
    "Startup did not render geographic data: " + JSON.stringify(startup),
  );
for (const p of startup.projection)
  if (
    Math.hypot(p.source[0] - p.browser[0], p.source[1] - p.browser[1]) > 0.001
  )
    throw Error("Python/browser projection disagreement");
const visits = [];
for (const [name, lon, lat] of [
  ["marina", 80.282, 13.052],
  ["mylapore", 80.27, 13.034],
  ["adyar", 80.255, 13.006],
  ["guindy", 80.225, 13.008],
]) {
  await page.evaluate(async ({ lon, lat }) => window.atlas.visit(lon, lat), {
    lon,
    lat,
  });
  await page.waitForTimeout(1000);
  visits.push({ name, ...(await page.evaluate(() => window.atlas.stats())) });
  await page.screenshot({
    path: `data/chennai/validation/browser/${name}.png`,
  });
  console.log("VISIT", name, visits.at(-1).resident, visits.at(-1).drawCalls);
}
await page.selectOption("#quality", "low");
await page.waitForTimeout(1200);
const low = await page.evaluate(() => window.atlas.stats());
if (low.resident > 4) throw Error("Low preset loaded too many sectors");
await page.selectOption("#quality", "medium");
await page.waitForTimeout(1200);
await page.selectOption("#mode", "fly");
await page.locator("#canvas canvas").click({ position: { x: 900, y: 450 } });
const flyBefore = await page.evaluate(() => window.atlas.stats().cameraPosition);
await page.keyboard.down("KeyW");
await page.waitForTimeout(400);
const flyAfter = await page.evaluate(() => window.atlas.stats().cameraPosition);
if (JSON.stringify(flyBefore) === JSON.stringify(flyAfter)) throw Error("Free-fly key did not move the camera");
await page.evaluate(() => window.dispatchEvent(new Event("blur")));
const afterBlur = await page.evaluate(() => window.atlas.stats());
if (afterBlur.heldKeys.length) throw Error("Blur left movement keys held");
await page.waitForTimeout(200);
const settledBlur = await page.evaluate(() => window.atlas.stats().cameraPosition);
if (Math.hypot(...settledBlur.map((v,i)=>v-afterBlur.cameraPosition[i]))>.001) throw Error("Camera kept moving after blur");
await page.keyboard.up("KeyW");
// Synthetic visibility event checks the application handler; it is not an OS/tab visibility claim.
await page.evaluate(() => { Object.defineProperty(document,"hidden",{configurable:true,get:()=>true}); document.dispatchEvent(new Event("visibilitychange")); });
const hidden = await page.evaluate(() => window.atlas.stats());
await page.waitForTimeout(150);
const hiddenAfter = await page.evaluate(() => window.atlas.stats());
if (!hidden.paused || hidden.frames !== hiddenAfter.frames) throw Error("Hidden-state handler did not pause rendering");
await page.evaluate(() => { delete document.hidden; document.dispatchEvent(new Event("visibilitychange")); });
await page.waitForTimeout(200);
const resumed = await page.evaluate(() => window.atlas.stats());
if (resumed.paused || resumed.frames <= hidden.frames) throw Error("Visibility recovery failed");
const focusChecks = { freeFlyMoved: true, blurClearedKeys: true, visibility: "synthetic document.hidden event; rendering paused and resumed" };
await page.locator("details").evaluate((e) => (e.open = true));
await page.locator("#roads").check();
await page.setViewportSize({ width: 390, height: 844 });
await page.screenshot({ path: "data/chennai/validation/browser/mobile.png" });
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
  touchPoints: [{ x: 240, y: 350, id: 1 }],
});
await cdp.send("Input.dispatchTouchEvent", {
  type: "touchMove",
  touchPoints: [{ x: 300, y: 400, id: 1 }],
});
await cdp.send("Input.dispatchTouchEvent", {
  type: "touchEnd",
  touchPoints: [],
});
await page.waitForTimeout(350);
const touchAfter = await page.evaluate(
  () => window.atlas.stats().cameraPosition,
);
if (JSON.stringify(touchBefore) === JSON.stringify(touchAfter))
  throw Error("Touch orbit did not move camera");
await page.locator("#toggle").click();
await page.screenshot({
  path: "data/chennai/validation/browser/mobile-controls.png",
});
await page.setViewportSize({ width: 768, height: 768 });
const manifest = await page.evaluate(() => window.atlas.manifest);
let n = 0;
const requestedSectors = process.env.WORLD_SECTORS?.split(",");
for (const sector of manifest.sectors) {
  if (requestedSectors && !requestedSectors.includes(sector.id)) continue;
  if (process.env.WORLD_LIMIT && n >= Number(process.env.WORLD_LIMIT)) break;
  await page.evaluate(
    async (id) => window.atlas.focusSector(id, true),
    sector.id,
  );
  await page.waitForTimeout(40);
  const captureState = await page.evaluate(() => window.atlas.stats());
  if (
    captureState.errors.length ||
    captureState.resident !== 1 ||
    captureState.triangles === 0
  )
    throw Error(
      "Invalid sector capture " +
        sector.id +
        ": " +
        JSON.stringify(captureState),
    );
  const png = await page.evaluate(() => window.atlas.screenshot());
  const dir = path.join("data/chennai/validation", sector.id);
  fs.mkdirSync(dir, { recursive: true });
  fs.writeFileSync(
    path.join(dir, "performance.json"),
    JSON.stringify(await page.evaluate(() => window.atlas.stats()), null, 2),
  );
  fs.writeFileSync(
    path.join(dir, "generated.png"),
    Buffer.from(png.split(",")[1], "base64"),
  );
  if (++n % 10 === 0) console.log("RENDERED", n, "/", manifest.sectors.length);
}
const final = await page.evaluate(() => window.atlas.stats());
fs.writeFileSync(
  process.env.WORLD_SECTORS ? "data/chennai/validation/browser/targeted-report.json" : process.env.WORLD_LIMIT === "0" ? "data/chennai/validation/browser/performance-report.json" : "data/chennai/validation/browser/report.json",
  JSON.stringify(
    {
      browser: "Chromium ANGLE SwiftShader software WebGL",
      startup,
      visits,
      low,
      final,
      errors,
      rendered: n,
      sectors: requestedSectors ?? null,
      focusChecks,
      touch: { before: touchBefore, after: touchAfter },
    },
    null,
    2,
  ),
);
await browser.close();
if (errors.length || final.errors.length)
  throw Error([...errors, ...final.errors].join("\n"));
console.log("Browser validation complete", n);
