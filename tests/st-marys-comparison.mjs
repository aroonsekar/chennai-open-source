import { chromium } from "playwright";
import fs from "node:fs";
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
const page = await browser.newPage(),
  errors = [];
page.on("pageerror", (e) => errors.push(e.message));
try {
  await page.goto(
    "http://127.0.0.1:5173/tests/fixtures/st-marys-inspection.html",
  );
  await page.waitForFunction(() => window.studyResult, {}, { timeout: 120000 });
  const result = await page.evaluate(() => window.studyResult);
  if (errors.length) throw Error(errors.join("\n"));
  const folder = "data/chennai/validation/st-marys-church";
  fs.mkdirSync(folder, { recursive: true });
  fs.mkdirSync("data/chennai/experiments/st-marys", { recursive: true });
  fs.writeFileSync(
    `${folder}/generated.png`,
    Buffer.from(result.image.split(",")[1], "base64"),
  );
  fs.writeFileSync(
    "data/chennai/experiments/st-marys/actual-mesh.json",
    JSON.stringify(result.meshes),
  );
  fs.writeFileSync(
    `${folder}/capture.json`,
    JSON.stringify(
      {
        date: new Date().toISOString(),
        bounds: result.bounds,
        origin: result.origin,
        drawCalls: result.drawCalls,
        triangles: result.triangles,
        renderer:
          "Cloud Chromium SwiftShader, actual 3D geometry orthographic view; categorical materials only",
        orientation: "north-up",
        metres_per_pixel: 200 / 768,
        errors,
      },
      null,
      2,
    ),
  );
  console.log("Actual St Mary’s geometry captured", result.triangles);
} finally {
  await browser.close();
}
