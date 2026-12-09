import { chromium } from "playwright";
import fs from "node:fs";
import proj4 from "proj4";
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
const quality = process.env.WORLD_FLIGHT_QUALITY || "low",
  suffix = quality === "low" ? "" : `-${quality}`;
const page = await browser.newPage({ viewport: { width: 1280, height: 900 } }),
  errors = [],
  samples = [];
page.on("pageerror", (e) => errors.push(e.message));
page.on("console", (m) => {
  if (m.type() === "error") errors.push(m.text());
});
const utm = (ll) =>
  proj4("EPSG:4326", "+proj=utm +zone=44 +datum=WGS84 +units=m +no_defs", ll);
const candidateRoot = process.env.WORLD_FLIGHT_CANDIDATE_ROOT;
const south02 = process.env.WORLD_FLIGHT_SOUTH02 === "1";
const band = process.env.WORLD_FLIGHT_BAND
  ? JSON.parse(process.env.WORLD_FLIGHT_BAND) : null;
if (band && (!/^south-\d{2}$/.test(band.id) || !Array.isArray(band.start) ||
  band.start.length !== 2 || !band.start.every(Number.isFinite) ||
  !Number.isFinite(band.boundary) || band.start[1] <= band.boundary))
  throw Error("Invalid explicit acquisition-band flight specification");
const southernPublic = process.env.WORLD_FLIGHT_SOUTHERN_PUBLIC === "1";
const boundaryPublic = process.env.WORLD_FLIGHT_BOUNDARY_PUBLIC === "1";
const reportRoot =
  process.env.WORLD_FLIGHT_REPORT_ROOT ?? "data/chennai/validation/browser";
fs.mkdirSync(reportRoot, { recursive: true });
if (candidateRoot) {
  const candidate = JSON.parse(
    fs.readFileSync(`${candidateRoot}/manifest.json`),
  );
  const core = JSON.parse(fs.readFileSync("public/world/manifest.json"));
  const ids = new Set(candidate.sectors.map((s) => s.id));
  const combined = {
    ...core,
    default: [80.25, 12.935],
    sectors: [
      ...core.sectors.filter((s) => !ids.has(s.id)),
      ...candidate.sectors,
    ],
  };
  await page.route("**/world/manifest.json", (r) =>
    r.fulfill({ json: combined }),
  );
  await page.route(/\/world\/utm44-[\d-]+\.json(?:\.gz)?$/, async (r) => {
    const file = new URL(r.request().url()).pathname.split("/").at(-1);
    const id = file.replace(/\.json(?:\.gz)?$/, "");
    if (ids.has(id))
      await r.fulfill({
        path: `${candidateRoot}/${file}`,
        contentType: file.endsWith(".gz")
          ? "application/octet-stream"
          : "application/json",
      });
    else await r.continue();
  });
}
await page.goto("http://127.0.0.1:5175/world.html");
await page.waitForFunction(() => window.atlas, {}, { timeout: 120000 });
await page.selectOption("#quality", quality);
if (band) await page.evaluate(([lon, lat]) => window.atlas.visit(lon, lat), band.start);
if (south02) await page.evaluate(() => window.atlas.visit(80.24, 12.855));
if (boundaryPublic) await page.evaluate(() => window.atlas.visit(80.24, 12.875));
if (southernPublic) await page.evaluate(() => window.atlas.visit(80.25, 12.935));
if (!candidateRoot && !southernPublic && !boundaryPublic && !south02 && !band) await page.selectOption("#neighbourhood", "chepauk");
await page.waitForTimeout(1200);
await page.locator("#canvas canvas").click({ position: { x: 900, y: 450 } });
const start = await page.evaluate(() => window.atlas.stats()),
  origin = utm(start.viewCoordinate),
  begin = Date.now();
let previous = null;
async function sample(leg) {
  const s = await page.evaluate(() => window.atlas.stats()),
    xy = utm(s.viewCoordinate),
    time = Date.now() - begin;
  if (s.errors.length || errors.length)
    throw Error(JSON.stringify({ errors, stream: s.errors }));
  if (s.lastRebaseDriftM > 0.000001)
    throw Error("Origin rebase displaced geographic coordinates");
  if (
    Math.max(Math.abs(s.cameraPosition[0]), Math.abs(s.cameraPosition[2])) >
    6000
  )
    throw Error("Camera left the bounded render frame");
  if (
    previous &&
    Math.hypot(xy[0] - previous.xy[0], xy[1] - previous.xy[1]) >
      (2500 * (time - previous.time)) / 1000 + 200
  )
    throw Error("Geographic discontinuity during keyboard flight");
  const row = {
    leg,
    time,
    xy,
    lonlat: s.viewCoordinate,
    rebases: s.originRebases,
    origin: s.originUTM,
    sectors: s.sectorIds,
    resident: s.resident,
    pending: s.pending,
  };
  samples.push(row);
  previous = row;
  return { ...s, distance: Math.hypot(xy[0] - origin[0], xy[1] - origin[1]) };
}
let far;
try {
  await page.keyboard.down("ShiftLeft");
  await page.keyboard.down("KeyS");
  await page.keyboard.down("KeyA");
  const deadline = Date.now() + 30000;
  do {
    await page.waitForTimeout(180);
    far = await sample("outward");
    if (Date.now() > deadline)
      throw Error("Keyboard flight did not reach 4.5 km");
  } while (far.distance < 4500);
  await page.keyboard.up("KeyS");
  await page.keyboard.up("KeyA");
  await page.keyboard.up("ShiftLeft");
  if (far.originRebases <= start.originRebases)
    throw Error("Continuous flight did not exercise rebasing");
  await page.waitForTimeout(900);
  await page.screenshot({
    path: `${reportRoot}/continuous-flight-${band ? band.id : south02 ? "south-02" : boundaryPublic ? "boundary-completion" : (candidateRoot || southernPublic) ? "southern-extension" : "central-v1"}${suffix}.png`,
  });
  await page.keyboard.down("ShiftLeft");
  await page.keyboard.down("KeyW");
  await page.keyboard.down("KeyD");
  const backDeadline = Date.now() + 30000;
  let back;
  do {
    await page.waitForTimeout(100);
    back = await sample("return");
    if (Date.now() > backDeadline)
      throw Error("Keyboard return did not reach starting neighbourhood");
  } while (back.distance > 200);
  await page.keyboard.up("KeyW");
  await page.keyboard.up("KeyD");
  await page.keyboard.up("ShiftLeft");
  await page.waitForTimeout(900);
  const end = await page.evaluate(() => window.atlas.stats());
  if (
    !band && !south02 && (candidateRoot || southernPublic) &&
    !(
      samples.some((s) => s.lonlat[1] < 12.9) &&
      samples.some((s) => s.lonlat[1] > 12.916)
    )
  )
    throw Error("Did not cross both southern boundaries");
  if (boundaryPublic && !(samples.some(s=>s.lonlat[1]<12.84&&s.sectors.includes("utm44-208-709")) && samples.some(s=>s.lonlat[1]>12.85))) throw Error("Keyboard flight did not enter new boundary coverage");
  if (south02 && !(samples.some(s=>s.lonlat[1]<12.82) && samples.some(s=>s.lonlat[1]>12.845))) throw Error("South-02 keyboard flight did not cross the new acquisition seam");
  if (band && !(samples.some(s => s.lonlat[1] < band.boundary - .01) && samples.some(s => s.lonlat[1] > band.boundary + .005)))
    throw Error("Keyboard travel did not cross the declared acquisition boundary in both directions");
  if (!end.resident || end.errors.length || end.heldKeys.length)
    throw Error("Flight recovery failed");
  const report = {
    quality,
    method: band
      ? `${candidateRoot ? "Test-only candidate HTTP substitution" : "Production public payloads"}. Initial atlas.visit selects ${band.start.join(", ")}. Actual Shift+S+A travels south across ${band.boundary}N to at least 0.01 degrees below; Shift+W+D returns. No teleport or camera mutation during either leg. Chromium SwiftShader.`
      : south02
      ? `${candidateRoot ? "Test-only candidate HTTP substitution" : "Production public payloads"}. Initial atlas.visit selects 80.24E/12.855N. Actual Shift+S+A travels south across 12.84N to below 12.82N; Shift+W+D returns. No teleport or camera mutation during either leg. Chromium SwiftShader.`
      : boundaryPublic
      ? "Production public payloads. Initial atlas.visit selects 80.24E/12.875N; actual Shift+S+A travel crosses the former 12.84N coverage boundary into cell 208-709, then Shift+W+D returns. No HTTP substitution, teleport or camera mutation during either leg. Chromium SwiftShader."
      : southernPublic
      ? "Production public payloads, with atlas.visit used only to select the starting coordinate 80.25E/12.935N. Actual Shift+S+A travel across the integration seam and 12.90N, then Shift+W+D back. No HTTP substitution, teleport or camera mutation during either leg. Chromium SwiftShader."
      : candidateRoot
      ? "Test-only candidate HTTP substitution and initial manifest view at 80.25E/12.935N. Actual Shift+S+A travel south across the retained/candidate seam and 12.90N acquisition boundary, then Shift+W+D back. No teleport or camera mutation during either leg. Chromium SwiftShader."
      : "Production public payloads. Actual Shift+S+A horizontal exploration from the Chepauk neighbourhood selector toward Alwarpet, then Shift+W+D back. No atlas.visit, focusSector, camera mutation or teleport shortcut during either leg. Chromium SwiftShader.",
    started: new Date(begin).toISOString(),
    outward_distance_m: far.distance,
    final_distance_from_start_m: back.distance,
    origin_rebases: end.originRebases - start.originRebases,
    maximum_rebase_drift_m: Math.max(
      ...[start, far, end].map((s) => s.lastRebaseDriftM),
    ),
    start,
    end,
    samples,
    errors,
  };
  fs.writeFileSync(
    `${reportRoot}/continuous-flight-report${suffix}.json`,
    JSON.stringify(report, null, 2),
  );
  console.log(
    "CONTINUOUS FLIGHT PASS",
    report.outward_distance_m,
    report.final_distance_from_start_m,
    report.origin_rebases,
  );
} finally {
  await browser.close();
}
