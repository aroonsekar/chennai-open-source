// Supplemental visual coverage in the user's central-Chennai focus; not traversal evidence.
import { chromium } from "playwright";
import fs from "node:fs";
fs.mkdirSync("data/chennai/roads/browser", { recursive: true });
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
const p = await browser.newPage({ viewport: { width: 1440, height: 900 } }),
  errors = [],
  sites = [];
p.on("pageerror", (e) => errors.push(e.message));
try {
  await p.goto("http://127.0.0.1:5175/roads.html");
  await p.waitForFunction(
    () => window.roadStudy?.ready,
    {},
    { timeout: 120000 },
  );
  const options = await p
    .locator("#site option")
    .evaluateAll((os) =>
      os.map((o) => ({ value: o.value, text: o.textContent })),
    );
  for (const [match, name] of [
    ["Anna Salai (Mount Road) · signals", "anna-salai"],
    ["North Usman Road · divider", "north-usman"],
    ["Kamarajar Salai · signals", "kamarajar"],
  ]) {
    const o = options.find((o) => o.text === match);
    assert.ok(o);
    await p.selectOption("#site", o.value);
    await p.waitForFunction(
      () => window.roadStudy.ready,
      {},
      { timeout: 120000 },
    );
    await p.locator('[data-view="street"]').click();
    await p.waitForTimeout(600);
    await p.screenshot({ path: `data/chennai/roads/browser/${name}.png` });
    sites.push(await p.evaluate(() => window.roadStudy));
  }
  assert.deepEqual(errors, []);
  fs.writeFileSync(
    "data/chennai/roads/browser/focus-report.json",
    JSON.stringify(
      {
        method:
          "Ordinary review-location selector; renders only, not walking or navigation evidence.",
        sites,
        errors,
      },
      null,
      2,
    ),
  );
  console.log("FOCUS ROAD CAPTURES PASS");
} finally {
  await browser.close();
}
