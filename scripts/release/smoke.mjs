import { chromium } from "playwright";
import fs from "node:fs";
import assert from "node:assert/strict";
const browser = await chromium.launch({
  executablePath: process.env.CHROMIUM_PATH || "/usr/bin/chromium",
  args: [
    "--no-sandbox",
    "--enable-unsafe-swiftshader",
    "--use-gl=angle",
    "--use-angle=swiftshader",
  ],
});
const page = await browser.newPage({ viewport: { width: 1280, height: 800 } }),
  errors = [],
  checked = [];
page.on("response", (r) => {
  if (r.status() >= 400) console.log("HTTP", r.status(), r.url());
});
page.on("pageerror", (e) => errors.push(e.message));
page.on("console", (m) => {
  if (m.type() === "error") errors.push(m.text());
});
try {
  for (const [route, global] of [
    ["/world.html", "atlas"],
    ["/character.html", "characterStudy"],
    ["/roads.html", "roadStudy"],
    ["/play.html", "polamWalker"],
    ["/auto.html", "polamChennai"],
  ]) {
    const r = await page.goto("http://127.0.0.1:5175" + route);
    assert.equal(r.status(), 200);
    await page.waitForFunction((name) => !!window[name], global, {
      timeout: 120000,
    });
    assert.ok(await page.locator("canvas").count());
    await page.waitForTimeout(250);
    checked.push(route);
  }
  for (const route of [
    "/world/coverage.html",
    "/world/inferred/south-01/",
    "/world/museum-study/",
    "/licenses/THIRD_PARTY_NOTICES.md",
    "/licenses/LICENSES/ODbL-1.0.txt",
  ]) {
    const r = await page.request.get("http://127.0.0.1:5175" + route);
    assert.equal(r.status(), 200);
    const body = await r.text();
    assert.ok(body.length > 100);
    checked.push(route);
  }
  assert.deepEqual(errors, []);
  fs.mkdirSync("artifacts/handoff", { recursive: true });
  fs.writeFileSync(
    "artifacts/handoff/route-smoke.json",
    JSON.stringify(
      {
        checked,
        errors,
        method:
          "Production browser route/initialisation and static notice smoke. Does not replace movement or geographic validation.",
      },
      null,
      2,
    ),
  );
  console.log("CLEAN RELEASE ROUTES PASS", checked);
} finally {
  await browser.close();
}
