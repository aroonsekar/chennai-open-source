import * as T from "three";
import { Ride, stops, validateSave } from "./game";
import "./style.css";
let saved = { earnings: 0, trips: 0 };
try {
  saved = validateSave(
    JSON.parse(localStorage.getItem("polam-save") || "null"),
  );
} catch {}
const ride = new Ride(saved);
let storageOK = true;
document.querySelector("#app")!.innerHTML =
  `<div id="view"></div><header><div class="brand">POLAM <i>Right!</i><small>A LITTLE CHENNAI RIDE</small></div><button id="pause" aria-label="Pause game">II</button></header><section class="objective"><span id="phase"></span><h1 id="place"></h1><p><span id="distance"></span> · <span id="status">Take it easy. The city can wait.</span></p></section><aside><canvas id="map" width="180" height="180" aria-label="Map: green player, orange target"></canvas><div class="stats"><b id="money"></b><span id="trips"></span></div></aside><div id="toast" role="status">Vanakkam! Your first passenger is just ahead.</div><footer><div id="prompt"></div><button id="action">Pick up · E</button><div class="help">WASD / arrows · Space brake · E interact · R unstuck · P pause</div><button id="reset">↺ Back to road</button></footer><div class="touch"><div><button data-key="left" aria-label="Steer left">‹</button><button data-key="right" aria-label="Steer right">›</button></div><div><button data-key="back" aria-label="Reverse">REV</button><button data-key="brake" aria-label="Brake">STOP</button><button data-key="forward" aria-label="Accelerate">GO ↑</button></div></div><div id="overlay" hidden><h2>A little breather</h2><p>Chennai will be right here.</p><button id="resume">Continue ride</button></div>`;
const el = (id: string) => document.getElementById(id)!;
const scene = new T.Scene();
scene.background = new T.Color("#c7e2de");
scene.fog = new T.Fog("#c7e2de", 85, 210);
const renderer = new T.WebGLRenderer({ antialias: true });
renderer.setPixelRatio(Math.min(devicePixelRatio, 1.7));
renderer.shadowMap.enabled = true;
renderer.shadowMap.type = T.PCFSoftShadowMap;
renderer.outputColorSpace = T.SRGBColorSpace;
el("view").append(renderer.domElement);
const camera = new T.PerspectiveCamera(48, 1, 0.1, 300);
scene.add(new T.HemisphereLight("#fff1d2", "#71958a", 2.5));
const sun = new T.DirectionalLight("#fff0cf", 3);
sun.position.set(-35, 60, 25);
sun.castShadow = true;
sun.shadow.mapSize.set(1024, 1024);
Object.assign(sun.shadow.camera, {
  left: -80,
  right: 80,
  top: 80,
  bottom: -80,
  far: 180,
});
sun.shadow.bias = -0.001;
scene.add(sun);
const boxGeo = new T.BoxGeometry(1, 1, 1),
  sphereGeo = new T.SphereGeometry(1, 10, 8),
  cylGeo = new T.CylinderGeometry(1, 1, 1, 10);
const mats = new Map<string, T.MeshStandardMaterial>();
function mat(c: string) {
  if (!mats.has(c))
    mats.set(c, new T.MeshStandardMaterial({ color: c, roughness: 0.85 }));
  return mats.get(c)!;
}
function mesh(
  g: T.BufferGeometry,
  c: string,
  x: number,
  y: number,
  z: number,
  sx: number,
  sy: number,
  sz: number,
  parent: T.Object3D = scene,
) {
  const m = new T.Mesh(g, mat(c));
  m.position.set(x, y, z);
  m.scale.set(sx, sy, sz);
  m.castShadow = sy > 1;
  m.receiveShadow = true;
  parent.add(m);
  return m;
}
function box(
  c: string,
  x: number,
  y: number,
  z: number,
  sx: number,
  sy: number,
  sz: number,
  p: T.Object3D = scene,
) {
  return mesh(boxGeo, c, x, y, z, sx, sy, sz, p);
}
box("#a7bd93", 0, -0.4, 0, 180, 0.7, 180);
box("#e8cf9d", 79, -0.2, 0, 22, 0.4, 180);
box("#78bdbd", 117, -0.3, 0, 54, 0.4, 230);
for (let i = 0; i < 8; i++)
  box("#c3dcd0", 91 + i * 4, 0.01, 0, 0.25, 0.03, 180);
for (const v of [-48, 0, 48]) {
  box("#7d8580", v, 0.015, 0, 12, 0.08, 116);
  box("#7d8580", 0, 0.02, v, 116, 0.08, 12);
  for (let n = -55; n < 58; n += 8) {
    if (Math.abs(n) % 48 > 8) {
      box("#ddcf9e", v, 0.065, n, 0.18, 0.015, 3);
      box("#ddcf9e", n, 0.07, v, 3, 0.015, 0.18);
    }
  }
}
const obstacles: { x: number; z: number; w: number; d: number }[] = [];
const colors = ["#e9b4a2", "#e5cd8e", "#bad0b1", "#d4b6c4", "#f1d7b1"];
let idx = 0;
function sign(text: string, x: number, y: number, z: number) {
  const c = document.createElement("canvas");
  c.width = 512;
  c.height = 96;
  const ctx = c.getContext("2d")!;
  ctx.fillStyle = "#275d52";
  ctx.fillRect(0, 0, 512, 96);
  ctx.fillStyle = "#fff0c9";
  ctx.font = "bold 36px sans-serif";
  ctx.textAlign = "center";
  ctx.fillText(text, 256, 60);
  const t = new T.CanvasTexture(c);
  const m = new T.Mesh(
    new T.PlaneGeometry(9, 1.7),
    new T.MeshBasicMaterial({ map: t }),
  );
  m.position.set(x, y, z);
  scene.add(m);
}
for (const x of [-25, 24])
  for (const z of [-25, 24]) {
    for (const dx of [-8, 8])
      for (const dz of [-8, 8]) {
        const h = 5 + (idx % 4) * 2;
        box(colors[idx++ % colors.length], x + dx, h / 2, z + dz, 12, h, 12);
        box("#f4e2bc", x + dx, h + 0.3, z + dz, 12.5, 0.6, 12.5);
        obstacles.push({ x: x + dx, z: z + dz, w: 7, d: 7 });
        for (let yy = 2; yy < h; yy += 3)
          for (const xx of [-3, 3])
            box("#537d79", x + dx + xx, yy, z + dz + 6.03, 1.8, 1.5, 0.08);
        box("#628779", x + dx, 1.5, z + dz + 6.1, 3, 3, 0.15);
      }
  }
box("#e0a47c", -9, 1.7, -5, 6, 3.4, 4);
box("#f5c94f", -9, 3.5, -3, 7, 0.3, 4);
sign("MYLAI TEA KADAI", -9, 3.1, -2.8);
for (let i = 0; i < 3; i++) {
  box("#78563d", -12 + i * 2, 0.7, -0.8, 1, 0.15, 1);
  box("#78563d", -12 + i * 2, 0.35, -0.8, 0.15, 0.7, 0.15);
}
sign("FLOWERS • POO KADAI", -18, 4, -10.8);
sign("BANYAN BOOKS", 16, 4, 38.2);
function palm(x: number, z: number) {
  mesh(cylGeo, "#a08055", x, 4, z, 0.4, 8, 0.4);
  for (let i = 0; i < 5; i++) {
    const a = (i * Math.PI * 2) / 5;
    const leaf = box(
      "#4f8f69",
      x + Math.sin(a) * 1.5,
      8,
      z + Math.cos(a) * 1.5,
      1,
      0.25,
      4,
    );
    leaf.rotation.y = a;
    leaf.rotation.x = 0.2;
  }
}
for (let z = -64; z < 70; z += 14) palm(68, z);
for (const [x, z] of [
  [-58, 15],
  [11, 10],
  [-10, 54],
  [-58, -58],
  [12, -57],
])
  palm(x, z);
for (let z = -48; z <= 48; z += 24) {
  box("#f8e1ad", 62, 0.8, z, 3, 0.3, 1);
  for (const x of [61, 63]) box("#5e7267", x, 0.4, z, 0.15, 0.8, 0.5);
}
mesh(cylGeo, "#f0e2c1", 63, 7, 55, 2, 14, 2);
for (const y of [3, 7, 11]) mesh(cylGeo, "#c96955", 63, y, 55, 2.02, 1.4, 2.02);
mesh(cylGeo, "#405e59", 63, 14.5, 55, 2.7, 1, 2.7);
function human(parent: T.Object3D, x: number, z: number, color: string) {
  const g = new T.Group();
  g.position.set(x, 0, z);
  parent.add(g);
  mesh(cylGeo, color, 0, 1.25, 0, 0.33, 0.9, 0.28, g);
  mesh(sphereGeo, "#ad7756", 0, 1.95, 0, 0.28, 0.3, 0.28, g);
  for (const a of [-0.18, 0.18]) box("#3d5052", a, 0.45, 0, 0.17, 0.9, 0.2, g);
  return g;
}
const passenger = human(scene, 2, 0, "#d97d69");
const auto = new T.Group();
scene.add(auto);
box("#205d49", 0, 0.7, 0, 1.9, 0.65, 3.1, auto);
box("#f0bd35", 0, 1.1, -0.85, 1.95, 0.6, 1.3, auto);
box("#28624c", 0, 1, -1.52, 1.6, 0.8, 0.18, auto);
box("#efc13b", 0, 1.5, 1.1, 1.9, 0.65, 0.6, auto);
box("#272f2b", 0, 2.4, 0.4, 2.05, 0.22, 2.65, auto);
for (const x of [-0.9, 0.9])
  for (const z of [-0.8, 1.3]) box("#e8ba39", x, 1.9, z, 0.09, 0.9, 0.09, auto);
const glass = new T.Mesh(
  new T.BoxGeometry(1.65, 0.7, 0.05),
  new T.MeshStandardMaterial({
    color: "#aedbda",
    transparent: true,
    opacity: 0.6,
  }),
);
glass.position.set(0, 1.9, -0.85);
auto.add(glass);
box("#81543a", 0, 1.18, 0.85, 1.5, 0.22, 0.7, auto);
box("#81543a", 0, 1.5, 1.15, 1.5, 0.6, 0.18, auto);
box("#4c4435", 0, 1.15, -0.35, 0.7, 0.2, 0.5, auto);
box("#303a33", 0, 1.55, -0.6, 0.7, 0.07, 0.1, auto);
for (const [x, z] of [
  [0, -1.12],
  [-0.95, 1],
  [0.95, 1],
]) {
  const w = mesh(cylGeo, "#26332e", x, 0.45, z, 0.43, 0.24, 0.43, auto);
  w.rotation.z = Math.PI / 2;
  const hub = mesh(cylGeo, "#b6b8a0", x, 0.45, z, 0.2, 0.26, 0.2, auto);
  hub.rotation.z = Math.PI / 2;
}
for (const x of [-0.63, 0.63])
  box("#fff0bd", x, 1.15, -1.63, 0.35, 0.28, 0.08, auto);
for (const x of [-1.12, 1.12]) {
  box("#2f423d", x, 1.8, -0.8, 0.35, 0.1, 0.1, auto);
  box("#b6d7d0", x * 1.12, 1.9, -0.8, 0.2, 0.28, 0.12, auto);
}
human(auto, 0, -0.3, "#e8dcc2").scale.setScalar(0.72);
const onboard = human(auto, 0, 0.7, "#d97d69");
onboard.scale.setScalar(0.68);
onboard.position.y = 0.65;
onboard.visible = false;
const marker = new T.Group();
scene.add(marker);
const ring = new T.Mesh(new T.TorusGeometry(3, 0.12, 6, 40), mat("#f1b440"));
ring.rotation.x = Math.PI / 2;
marker.add(ring);
const beam = mesh(cylGeo, "#f7ca5a", 0, 3, 0, 0.15, 5, 0.15, marker);
beam.castShadow = false;
const arrow = new T.Group();
auto.add(arrow);
arrow.position.y = 3.7;
const head = new T.Mesh(new T.ConeGeometry(0.35, 0.8, 3), mat("#fff2b2"));
head.rotation.x = -Math.PI / 2;
head.position.z = -0.5;
arrow.add(head);
box("#fff2b2", 0, 0, 0.1, 0.12, 0.1, 0.7, arrow);
let x = 0,
  z = 7,
  yaw = 0,
  speed = 0,
  paused = false,
  last = 0,
  noticeUntil = 0;
const held = new Set<string>(),
  pointers = new Map<number, string>();
const keyMap: Record<string, string> = {
  KeyW: "forward",
  ArrowUp: "forward",
  KeyS: "back",
  ArrowDown: "back",
  KeyA: "left",
  ArrowLeft: "left",
  KeyD: "right",
  ArrowRight: "right",
  Space: "brake",
};
function clear() {
  held.clear();
  pointers.clear();
  document
    .querySelectorAll("[data-key]")
    .forEach((b) => b.classList.remove("held"));
}
function pause(value: boolean) {
  paused = value;
  clear();
  el("overlay").hidden = !value;
  el("pause").textContent = value ? "▶" : "II";
}
function reset() {
  const roads = [-48, 0, 48];
  const near = (v: number) =>
    roads.reduce((a, b) => (Math.abs(b - v) < Math.abs(a - v) ? b : a));
  if (Math.abs(x - near(x)) < Math.abs(z - near(z))) x = near(x);
  else z = near(z);
  x = T.MathUtils.clamp(x, -55, 55);
  z = T.MathUtils.clamp(z, -55, 55);
  speed = 0;
  clear();
  toast("Back on the nearest road. Take your time.");
}
function toast(s: string) {
  el("toast").textContent = s;
  noticeUntil = performance.now() + 5000;
}
function interact() {
  const result = ride.interact(
    Math.hypot(x - ride.stop.x, z - ride.stop.z),
    speed,
  );
  if (!result) {
    toast("Move into the gold circle and stop to interact.");
    return;
  }
  if (result === "paid") {
    try {
      localStorage.setItem("polam-save", JSON.stringify(ride.save));
    } catch {
      storageOK = false;
    }
    toast(
      `Nandri! +₹${ride.fare}. Another passenger is ready here.${storageOK ? "" : " Saving unavailable."}`,
    );
  } else toast(`Passenger aboard. Let’s go to ${ride.stop.name}!`);
}
window.addEventListener("keydown", (e) => {
  if (keyMap[e.code]) {
    e.preventDefault();
    held.add(keyMap[e.code]);
  }
  if (!e.repeat) {
    if (e.code === "KeyE" && !paused) interact();
    if (e.code === "KeyR" && !paused) reset();
    if (e.code === "KeyP" || e.code === "Escape") pause(!paused);
  }
});
window.addEventListener("keyup", (e) => held.delete(keyMap[e.code]));
window.addEventListener("blur", () => pause(true));
document.addEventListener("visibilitychange", () => {
  if (document.hidden) pause(true);
  last = 0;
});
for (const b of document.querySelectorAll<HTMLButtonElement>("[data-key]")) {
  b.addEventListener("pointerdown", (e) => {
    e.preventDefault();
    if (paused) return;
    b.setPointerCapture(e.pointerId);
    pointers.set(e.pointerId, b.dataset.key!);
    b.classList.add("held");
  });
  const up = (e: PointerEvent) => {
    pointers.delete(e.pointerId);
    b.classList.remove("held");
  };
  b.addEventListener("pointerup", up);
  b.addEventListener("pointercancel", up);
  b.addEventListener("lostpointercapture", up);
}
el("action").onclick = () => {
  if (!paused) interact();
};
el("reset").onclick = reset;
el("pause").onclick = () => pause(!paused);
el("resume").onclick = () => pause(false);
function active(k: string) {
  if (held.has(k)) return true;
  for (const value of pointers.values()) if (value === k) return true;
  return false;
}
const desired = new T.Vector3(),
  look = new T.Vector3();
function resize() {
  camera.aspect = innerWidth / innerHeight;
  camera.updateProjectionMatrix();
  renderer.setSize(innerWidth, innerHeight);
}
window.addEventListener("resize", resize);
resize();
const ctx = (el("map") as HTMLCanvasElement).getContext("2d")!;
function map() {
  ctx.fillStyle = "#e2dfbf";
  ctx.fillRect(0, 0, 180, 180);
  ctx.fillStyle = "#8abcb6";
  ctx.fillRect(164, 0, 16, 180);
  ctx.strokeStyle = "#a0a493";
  ctx.lineWidth = 11;
  for (const v of [-48, 0, 48]) {
    const a = 90 + v * 1.35;
    ctx.beginPath();
    ctx.moveTo(a, 10);
    ctx.lineTo(a, 170);
    ctx.moveTo(10, a);
    ctx.lineTo(170, a);
    ctx.stroke();
  }
  ctx.fillStyle = "#d58e28";
  ctx.beginPath();
  ctx.arc(90 + ride.stop.x * 1.35, 90 + ride.stop.z * 1.35, 5, 0, Math.PI * 2);
  ctx.fill();
  ctx.save();
  ctx.translate(90 + x * 1.35, 90 + z * 1.35);
  ctx.rotate(-yaw);
  ctx.fillStyle = "#17594b";
  ctx.beginPath();
  ctx.moveTo(0, -7);
  ctx.lineTo(-5, 5);
  ctx.lineTo(5, 5);
  ctx.closePath();
  ctx.fill();
  ctx.restore();
}
function frame(now: number) {
  requestAnimationFrame(frame);
  const dt = last ? Math.min((now - last) / 1000, 0.04) : 0;
  last = now;
  if (!paused) {
    const throttle = Number(active("forward")) - Number(active("back"));
    if (active("brake")) speed *= Math.exp(-10 * dt);
    else if (throttle) speed += throttle * 9 * dt;
    else speed *= Math.exp(-2.2 * dt);
    speed = T.MathUtils.clamp(speed, -5, 13);
    if (Math.abs(speed) < 0.03) speed = 0;
    yaw +=
      (Number(active("left")) - Number(active("right"))) *
      1.65 *
      dt *
      T.MathUtils.clamp(speed / 4, -1, 1);
    const nx = x - Math.sin(yaw) * speed * dt,
      nz = z - Math.cos(yaw) * speed * dt;
    const hit =
      Math.abs(nx) > 58 ||
      Math.abs(nz) > 58 ||
      obstacles.some(
        (o) => Math.abs(nx - o.x) < o.w + 1 && Math.abs(nz - o.z) < o.d + 1,
      );
    if (hit) speed *= -0.15;
    else {
      x = nx;
      z = nz;
    }
  }
  auto.position.set(x, 0.04, z);
  auto.rotation.y = yaw;
  onboard.visible = ride.phase === "riding";
  passenger.visible = ride.phase === "pickup";
  passenger.position.set(ride.stop.x + 2, 0, ride.stop.z);
  marker.position.set(ride.stop.x, 0.15, ride.stop.z);
  beam.position.y = 3 + Math.sin(now * 0.002) * 0.3;
  arrow.rotation.y = Math.atan2(x - ride.stop.x, z - ride.stop.z) - yaw;
  const zoom = T.MathUtils.clamp(0.9 / camera.aspect, 1, 1.65);
  desired.set(
    x + Math.sin(yaw) * 15 * zoom,
    12 * zoom,
    z + Math.cos(yaw) * 15 * zoom,
  );
  camera.position.lerp(desired, 1 - Math.exp(-5 * Math.max(dt, 0.016)));
  look.set(x, 1.1, z);
  camera.lookAt(look);
  const d = Math.hypot(x - ride.stop.x, z - ride.stop.z);
  el("phase").textContent =
    ride.phase === "pickup"
      ? "01 / PICK UP A PASSENGER"
      : "02 / ENJOY THE RIDE";
  el("place").textContent = ride.stop.name;
  el("distance").textContent = `${Math.round(d)} m away`;
  el("status").textContent =
    ride.phase === "riding" ? "Passenger aboard" : "Follow the golden marker";
  el("money").textContent = `₹${ride.save.earnings}`;
  el("trips").textContent = `${ride.save.trips} trips completed`;
  el("prompt").textContent =
    d < 4.8
      ? Math.abs(speed) < 0.8
        ? "Ready when you are."
        : "Slow down to stop here."
      : "Follow the arrow. No rush.";
  el("action").textContent =
    ride.phase === "pickup" ? "Pick up · E" : `Drop off · ₹${ride.fare} · E`;
  el("action").classList.toggle("ready", d < 4.8 && Math.abs(speed) < 0.8);
  el("toast").style.opacity = now < noticeUntil ? "1" : "0";
  map();
  renderer.render(scene, camera);
}
requestAnimationFrame(frame);
toast("Vanakkam! Drive into the golden circle, stop, and press E.");
// Read-only telemetry for repeatable browser validation. No movement or ride shortcuts.
Object.defineProperty(window, "polam", {
  get: () => ({
    x,
    z,
    yaw,
    speed,
    phase: ride.phase,
    target: { ...ride.stop },
    save: { ...ride.save },
    paused,
    pointers: pointers.size,
    drawCalls: renderer.info.render.calls,
  }),
});
