import { chromium } from "playwright";
import fs from "node:fs";
fs.mkdirSync("artifacts", { recursive: true });
const browser = await chromium.launch({
  executablePath:
    process.env.CHROMIUM_PATH ||
    (fs.existsSync("/usr/bin/chromium") ? "/usr/bin/chromium" : undefined),
  headless: true,
  args: [
    "--no-sandbox",
    "--enable-unsafe-swiftshader",
    "--use-gl=angle",
    "--use-angle=swiftshader",
  ],
});
const page = await browser.newPage({ viewport: { width: 1280, height: 800 } });
const errors = [];
page.on("pageerror", (e) => errors.push(e.message));
page.on("console", (m) => {
  if (m.type() === "error") errors.push(m.text());
});
await page.goto("http://127.0.0.1:5175");
await page.waitForFunction(() => window.polam);
await page.waitForTimeout(1500);
await page.screenshot({ path: "artifacts/desktop-start.png" });
const state = () => page.evaluate(() => window.polam);
const keys = new Set();
async function control(next) {
  for (const k of keys)
    if (!next.includes(k)) {
      await page.keyboard.up(k);
      keys.delete(k);
    }
  for (const k of next)
    if (!keys.has(k)) {
      await page.keyboard.down(k);
      keys.add(k);
    }
}
async function stop() {
  await control(["Space"]);
  await page.waitForTimeout(650);
  await control([]);
}
async function drive(tx, tz) {
  let count = 0;
  while (count++ < 900) {
    const s = await state(),
      dx = tx - s.x,
      dz = tz - s.z,
      d = Math.hypot(dx, dz);
    if (d < 2.4) {
      await stop();
      return;
    }
    const desired = Math.atan2(-dx, -dz);
    let angle = Math.atan2(
      Math.sin(desired - s.yaw),
      Math.cos(desired - s.yaw),
    );
    const next = [];
    if (Math.abs(angle) > 0.11)
      next.push(angle > 0 ? "ArrowLeft" : "ArrowRight");
    if (s.speed > (d < 9 ? 3 : 6) || (Math.abs(angle) > 1 && s.speed > 2.5))
      next.push("Space");
    else next.push("ArrowUp");
    await control(next);
    await page.waitForTimeout(90);
    if (count % 100 === 0) console.log("drive", tx, tz, await state());
  }
  throw Error("Driving failed " + JSON.stringify(await state()));
}
await drive(0, 0);
await page.keyboard.press("KeyE");
await page.waitForTimeout(100);
let s = await state();
if (s.phase !== "riding") throw Error("Did not board");
console.log("BOARDED", s);
await page.screenshot({ path: "artifacts/passenger-aboard.png" });
// All travel uses key events. Move through the central intersection, then along connected roads.
const target = s.target;
if (Math.abs(target.z) > 1) await drive(0, target.z);
if (Math.abs(target.x) > 1) await drive(target.x, target.z);
if (target.x === 0 && target.z === 0) await drive(0, 0);
await stop();
s = await state();
console.log("ARRIVED", s);
await page.keyboard.press("KeyE");
await page.waitForTimeout(200);
s = await state();
if (s.save.trips !== 1 || s.phase !== "pickup")
  throw Error("No paid trip " + JSON.stringify(s));
await page.screenshot({ path: "artifacts/paid-trip.png" });
const earned = s.save.earnings;
await page.reload();
await page.waitForFunction(() => window.polam);
s = await state();
if (s.save.earnings !== earned || s.save.trips !== 1 || s.phase !== "pickup")
  throw Error("Persistence failed");
await page.keyboard.down("ArrowUp");
await page.evaluate(() => window.dispatchEvent(new Event("blur")));
await page.keyboard.up("ArrowUp");
if (!(await state()).paused) throw Error("Blur did not pause");
await page.locator("#resume").click();
await page.waitForTimeout(400);
if (Math.abs((await state()).speed) > 0.1)
  throw Error("Stuck throttle after blur");
await page.setViewportSize({ width: 390, height: 844 });
await page.screenshot({ path: "artifacts/mobile.png" });
// Real CDP touch streams establish active pointers and exercise capture and cancellation.
const cdp = await page.context().newCDPSession(page);
await cdp.send("Emulation.setTouchEmulationEnabled", {
  enabled: true,
  maxTouchPoints: 5,
});
const go = await page.locator("[data-key=forward]").boundingBox(),
  left = await page.locator("[data-key=left]").boundingBox();
const pt = (b, id) => ({
  x: b.x + b.width / 2,
  y: b.y + b.height / 2,
  id,
  radiusX: 4,
  radiusY: 4,
  force: 1,
});
await cdp.send("Input.dispatchTouchEvent", {
  type: "touchStart",
  touchPoints: [pt(go, 1), pt(left, 2)],
});
await page.waitForTimeout(700);
const touch = await state();
if (touch.pointers !== 2 || touch.speed <= 0 || Math.abs(touch.yaw) < 0.01)
  throw Error("Simultaneous touch failed " + JSON.stringify(touch));
await cdp.send("Input.dispatchTouchEvent", {
  type: "touchCancel",
  touchPoints: [],
});
await page.waitForTimeout(150);
const canceled = await state();
if (canceled.pointers !== 0) throw Error("Touch cancellation failed");
await page.keyboard.press("KeyR");
await page.waitForTimeout(200);
await page.screenshot({ path: "artifacts/mobile.png" });
console.log("TOUCH", touch, canceled);
fs.writeFileSync(
  "artifacts/browser-report.json",
  JSON.stringify({ earned, final: s, touch, canceled, errors }, null, 2),
);
await browser.close();
if (errors.length) throw Error(errors.join("\n"));
