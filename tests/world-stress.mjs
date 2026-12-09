import { chromium } from "playwright";
import fs from "node:fs";
import proj4 from "proj4";
const browser = await chromium.launch({
  executablePath: process.env.CHROMIUM_PATH || "/usr/bin/chromium",
  args: [
    "--no-sandbox",
    "--enable-unsafe-swiftshader",
    "--use-gl=angle",
    "--use-angle=swiftshader",
  ],
});
const page = await browser.newPage({ viewport: { width: 1280, height: 900 } });
const errors = [];
page.on("pageerror", (e) => errors.push(String(e)));
page.on("console", (m) => {
  if (m.type() === "error") errors.push(m.text());
});
const candidateRoot = process.env.WORLD_STRESS_CANDIDATE_ROOT;
if (candidateRoot) {
  const candidate = JSON.parse(
    fs.readFileSync(`${candidateRoot}/manifest.json`),
  );
  const core = JSON.parse(fs.readFileSync("public/world/manifest.json"));
  const ids = new Set(candidate.sectors.map((s) => s.id));
  const m = {
    ...core,
    sectors: [
      ...core.sectors.filter((s) => !ids.has(s.id)),
      ...candidate.sectors,
    ],
  };
  await page.route("**/world/manifest.json", (r) => r.fulfill({ json: m }));
  await page.route(/\/world\/utm44-[\d-]+\.json(?:\.gz)?$/, (r) => {
    const file = new URL(r.request().url()).pathname.split("/").at(-1);
    const id = file.replace(/\.json(?:\.gz)?$/, "");
    return ids.has(id)
      ? r.fulfill({
          path: `${candidateRoot}/${file}`,
          contentType: file.endsWith(".gz")
            ? "application/octet-stream"
            : "application/json",
        })
      : r.continue();
  });
}
await page.goto("http://127.0.0.1:5175/world.html");
await page.waitForFunction(() => window.atlas, {}, { timeout: 120000 });
const southern = process.env.WORLD_STRESS_SOUTHERN === "1",
  boundary = process.env.WORLD_STRESS_BOUNDARY === "1";
const boundaryIds = process.env.WORLD_STRESS_CELLS?.split(",") ?? [
  "utm44-205-710",
  "utm44-205-711",
  "utm44-208-709",
  "utm44-209-709",
];
const cdp = await page.context().newCDPSession(page);
const locations = [
  [80.275, 13.074],
  [80.282, 13.052],
  [80.27, 13.034],
  [80.255, 13.006],
  [80.225, 13.008],
];
if (southern) locations.push([80.25, 12.89], [80.225, 12.855], [80.28, 12.86]);
const cycles = [],
  boundaryVisits = [];
if (boundary) {
  const m = JSON.parse(
    fs.readFileSync(`${candidateRoot ?? "public/world"}/manifest.json`),
  );
  for (const id of boundaryIds) {
    const s = m.sectors.find((s) => s.id === id);
    locations.push(
      proj4("+proj=utm +zone=44 +datum=WGS84 +units=m +no_defs", "EPSG:4326", [
        s.origin[0] + 1000,
        s.origin[1] - 1000,
      ]),
    );
  }
}
for (let cycle = 0; cycle < 5; cycle++) {
  for (const [index, [lon, lat]] of locations.entries()) {
    await page.evaluate(async ({ lon, lat }) => window.atlas.visit(lon, lat), {
      lon,
      lat,
    });
    await page.waitForTimeout(200);
    if (boundary && index >= locations.length - boundaryIds.length) {
      const state = await page.evaluate(() => window.atlas.stats());
      const id = boundaryIds[index - (locations.length - boundaryIds.length)];
      if (!state.sectorIds.includes(id) || state.errors.length)
        throw Error("Boundary visit did not load " + id);
      boundaryVisits.push({
        cycle,
        id,
        resident: state.resident,
        sectorIds: state.sectorIds,
        geometries: state.geometries,
      });
    }
  }
  await page.evaluate(() => window.atlas.visit(80.275, 13.074));
  await page.waitForTimeout(300);
  await cdp.send("HeapProfiler.collectGarbage");
  const s = await page.evaluate(() => window.atlas.stats());
  cycles.push(s);
  if (
    s.resident < 1 ||
    s.triangles < 1 ||
    s.resident > 4 ||
    s.cache > 16 ||
    s.errors.length
  )
    throw Error("Streaming bound failure");
  console.log("CYCLE", cycle, s.geometries, s.heapBytes);
}
await page.selectOption("#quality", "high");
await page.waitForFunction(
  () => window.atlas.stats().pending === 0,
  {},
  { timeout: 120000 },
);
await page.waitForTimeout(3000);
const high = await page.evaluate(() => window.atlas.stats());
await page.selectOption("#quality", "low");
await page.waitForTimeout(1500);
await cdp.send("HeapProfiler.collectGarbage");
const recovered = await page.evaluate(() => window.atlas.stats());
if (
  high.resident <= 4 ||
  high.triangles < 1 ||
  recovered.resident < 1 ||
  recovered.triangles < 1 ||
  recovered.resident > 4 ||
  recovered.geometries > cycles.at(-1).geometries + 2 ||
  recovered.errors.length
)
  throw Error("High-to-low resource recovery failed");
const report = {
  method: `${candidateRoot ? "Candidate HTTP substitution. " : "Production payloads. "}Chromium SwiftShader, 5 cycles × ${locations.length} coordinate visits plus return to Central; forced CDP GC at each cycle end measures retained heap, not normal frame GC behavior. High-preset sample is short and frame-time window includes prior traversal.`,
  locations,
  cycles,
  high,
  recovered,
  boundaryVisits,
  errors,
};
const reportRoot = process.env.WORLD_STRESS_REPORT_ROOT;
fs.mkdirSync(reportRoot ?? "data/chennai/validation/browser/boundary-halo-01", {
  recursive: true,
});
fs.writeFileSync(
  reportRoot
    ? `${reportRoot}/stress-report.json`
    : boundary
      ? "data/chennai/validation/browser/boundary-halo-01/stress-report.json"
      : southern
        ? "data/chennai/validation/browser/south-01/stress-report.json"
        : "data/chennai/validation/browser/stress-report.json",
  JSON.stringify(report, null, 2),
);
await browser.close();
if (errors.length) throw Error(errors.join("\n"));
console.log("STRESS PASS", high.resident, high.triangles, recovered.geometries);
