import * as T from "three";
import { Courier } from "../walking/character";
import { Courier as Baseline } from "./baseline";
import { Walker, BODY, type WalkGround } from "../walking/controller";
import "./style.css";
const el = (id: string) => document.getElementById(id)!;
document.querySelector("#app")!.innerHTML =
  `<header><strong>POLAM RIGHT / CHARACTER STUDY 02</strong><a href="/play.html">Play in Chennai ↗</a></header><nav><label>View <select id="view"><option value="front">Front</option><option value="side">Side</option><option value="back">Back</option><option value="quarter">Three-quarter</option></select></label><label>Compare <select id="model"><option value="both">Before / After</option><option value="current">Refined only</option><option value="baseline">Previous only</option></select></label><label>Motion <select id="motion"><option value="idle">Idle</option><option value="walk">Walk</option><option value="run">Run</option><option value="jump">Jump cycle</option><option value="play">Play the scale yard</option></select></label><button id="freeze">Freeze pose</button><label>Time <input id="time" type="range" min="0" max="3" step="0.0166667" value="0"></label></nav><div id="scene"></div><div id="labels"><span>BEFORE · c86dbfc</span><span>AFTER · articulated courier</span></div><aside id="metrics"></aside><footer>Same height, lighting and camera for both models. Physics values are ours; reference internals are unknown.<br><span id="help">Choose a view and motion; freeze and scrub to compare poses.</span></footer>`;
const scene = new T.Scene();
scene.background = new T.Color("#e6e6df");
scene.add(new T.HemisphereLight("#fffdf0", "#6a7780", 2.1));
const sun = new T.DirectionalLight("#fff8ec", 2.3);
sun.position.set(-3, 6, -4);
scene.add(sun);
const renderer = new T.WebGLRenderer({ antialias: true });
renderer.setPixelRatio(Math.min(devicePixelRatio, 1.25));
renderer.toneMapping = T.ACESFilmicToneMapping;
renderer.toneMappingExposure = 1;
el("scene").append(renderer.domElement);
const camera = new T.OrthographicCamera(-2, 2, 1.2, -1.2, 0.01, 60),
  current = new Courier(scene),
  baseline = new Baseline(scene);
const floor = new T.Mesh(
  new T.PlaneGeometry(30, 30),
  new T.MeshToonMaterial({ color: "#d1d5ce" }),
);
floor.rotation.x = -Math.PI / 2;
floor.position.y = -0.025;
scene.add(floor);
const grid = new T.GridHelper(20, 40, "#adb9ad", "#c3cbc0");
grid.position.y = -0.018;
scene.add(grid);
const scale = new T.Group();
scene.add(scale);
const material = new T.MeshToonMaterial({ color: "#9eb5af" });
function box(
  x: number,
  y: number,
  z: number,
  sx: number,
  sy: number,
  sz: number,
  color?: string,
) {
  const m = new T.Mesh(
    new T.BoxGeometry(sx, sy, sz),
    color ? new T.MeshToonMaterial({ color }) : material,
  );
  m.position.set(x, y, z);
  scale.add(m);
}
// 2.1 m clear door, 15 cm step, one solid wall. Dedicated review fixture, not map geometry.
box(-1.5, 1.1, -3, 0.2, 2.2, 0.25);
box(-0.5, 1.1, -3, 0.2, 2.2, 0.25);
box(-1, 2.15, -3, 1.2, 0.1, 0.25);
box(1, 0.075, -1, 1, 0.15, 1, "#c0aa7a");
box(2.5, 1, -2, 0.25, 2, 3);
const ground: WalkGround = {
  floor: (x, z) => (Math.abs(x - 1) < 0.5 && Math.abs(z + 1) < 0.5 ? 0.15 : 0),
  blocked: (x, z, y, r, h) => {
    const walls = [
      [-1.6, -1.4, -3.125, -2.875, 0, 2.2],
      [-0.6, -0.4, -3.125, -2.875, 0, 2.2],
      [2.375, 2.625, -3.5, -0.5, 0, 2],
      [-1.6, -0.4, -3.125, -2.875, 2.1, 2.2],
    ];
    return walls.some(
      ([x0, x1, z0, z1, y0, y1]) =>
        y < y1 &&
        y + h > y0 &&
        x + r > x0 &&
        x - r < x1 &&
        z + r > z0 &&
        z - r < z1,
    );
  },
};
let walker = new Walker(0, 0, 0),
  last = 0,
  time = 0,
  frozen = false,
  jumpTap = false;
const keys = new Set<string>();
let view = "front",
  model = "both",
  motion = "idle";
function layout() {
  const w = innerWidth,
    h = Math.max(200, innerHeight - 180);
  renderer.setSize(w, h);
  const span = motion === "play" ? 6 : motion === "jump" ? 3.05 : 2.08;
  camera.left = (-span * w) / h / 2;
  camera.right = (span * w) / h / 2;
  camera.top = span / 2;
  camera.bottom = -span / 2;
  camera.updateProjectionMatrix();
  const aim =
    motion === "play"
      ? new T.Vector3(walker.x, 0.9, walker.z)
      : new T.Vector3(0, motion === "jump" ? 1.3 : 0.86, 0);
  const dirs: Record<string, number[]> = {
    front: [0, 0, -5],
    side: [-5, 0, 0],
    back: [0, 0, 5],
    quarter: [3, 0.8, -5],
  };
  const d = dirs[view];
  camera.position.set(aim.x + d[0], aim.y + d[1], aim.z + d[2]);
  camera.lookAt(aim);
}
function reset() {
  time = 0;
  walker = new Walker(0, 0, 0);
  keys.clear();
  jumpTap = false;
  current.root.rotation.set(0, 0, 0);
  baseline.root.rotation.set(0, 0, 0);
  layout();
}
for (const id of ["view", "model", "motion"])
  el(id).addEventListener("change", () => {
    view = (el("view") as HTMLSelectElement).value;
    model = (el("model") as HTMLSelectElement).value;
    motion = (el("motion") as HTMLSelectElement).value;
    if (motion === "play") {
      model = "current";
      (el("model") as HTMLSelectElement).value = "current";
      view = "quarter";
      (el("view") as HTMLSelectElement).value = "quarter";
    }
    reset();
  });
el("freeze").onclick = () => {
  frozen = !frozen;
  el("freeze").textContent = frozen ? "Resume" : "Freeze pose";
};
el("time").oninput = () => {
  frozen = true;
  time = Number((el("time") as HTMLInputElement).value);
  el("freeze").textContent = "Resume";
  applyPose(time, 0, true);
};
window.addEventListener("resize", layout);
window.addEventListener("keydown", (e) => {
  if (
    e.target instanceof HTMLSelectElement ||
    e.target instanceof HTMLInputElement
  )
    return;
  if (
    ["Space", "ArrowUp", "ArrowDown", "ArrowLeft", "ArrowRight"].includes(
      e.code,
    )
  )
    e.preventDefault();
  keys.add(e.code);
  if (e.code === "Space" && !e.repeat) jumpTap = true;
  if (e.code === "KeyR") reset();
});
window.addEventListener("keyup", (e) => keys.delete(e.code));
window.addEventListener("blur", () => {
  keys.clear();
  jumpTap = false;
});
document.addEventListener("visibilitychange", () => {
  keys.clear();
  jumpTap = false;
  last = 0;
});
function applyPose(t: number, dt = 0, replay = false) {
  const speed =
    motion === "walk"
      ? BODY.walk
      : motion === "run"
        ? BODY.sprint
        : motion === "play"
          ? walker.speed
          : 0;
  let y = 0,
    vy = 0,
    grounded = true;
  if (motion === "play") {
    y = walker.y;
    vy = walker.vy;
    grounded = walker.grounded;
    current.root.rotation.y = walker.yaw;
  }
  if (motion === "jump") {
    const jt = t % 1.5;
    y = Math.max(0, BODY.jump * jt - 0.5 * BODY.gravity * jt * jt);
    vy = y > 0 ? BODY.jump - BODY.gravity * jt : 0;
    grounded = y === 0;
  }
  const update = (dt: number, at: number) => {
    current.update(dt, speed, grounded, vy, 5, at);
    baseline.update(dt, speed, grounded, vy, 5, at);
  };
  if (replay) {
    // A fresh deterministic pair is unnecessary: advance to the selected elapsed phase via the explicit review API below.
    current.reviewPose(t, speed, grounded, vy);
    baseline.reviewPose(t, speed, grounded, vy);
  } else update(dt, t);
  current.root.visible = model !== "baseline";
  baseline.root.visible = model !== "current";
  scale.visible = motion === "play";
  el("labels").style.display =
    model === "both" && motion !== "play" ? "flex" : "none";
  if (motion === "play") {
    current.root.position.set(walker.x, walker.y, walker.z);
    current.root.rotation.y = walker.yaw;
    current.shadow.position.set(walker.x, 0.015, walker.z);
    layout();
  } else {
    const offset = model === "both" ? 0.52 : 0;
    const right = new T.Vector3()
      .crossVectors(
        new T.Vector3(0, 1, 0),
        camera.position.clone().sub(new T.Vector3(0, 0.86, 0)),
      )
      .normalize();
    current.root.position.set(right.x * offset, y, right.z * offset);
    baseline.root.position.set(-right.x * offset, y, -right.z * offset);
    current.shadow.position.set(right.x * offset, 0.01, right.z * offset);
    baseline.shadow.position.set(-right.x * offset, 0.01, -right.z * offset);
  }
  current.shadow.visible = current.root.visible;
  baseline.shadow.visible = baseline.root.visible;
  el("metrics").textContent =
    `1.72 m body · ${speed.toFixed(1)} m/s · knees ${current.pose.knees.map((a) => Math.round((a * 180) / Math.PI) + "°").join(" / ")} · LOD ${current.lod}`;
  el("help").textContent =
    motion === "play"
      ? "WASD move · Shift run · Space jump · R reset. Door clearance 2.1 m; step 0.15 m."
      : "Choose a view and motion; freeze and scrub to compare poses.";
}
function frame(now: number) {
  requestAnimationFrame(frame);
  const dt = last ? Math.min(0.2, (now - last) / 1000) : 0;
  last = now;
  if (document.hidden) return;
  if (!frozen) {
    time += dt;
    if (motion === "play") {
      const yaw = Math.atan2(3, -5),
        x =
          Number(keys.has("KeyD") || keys.has("ArrowRight")) -
          Number(keys.has("KeyA") || keys.has("ArrowLeft")),
        z =
          Number(keys.has("KeyS") || keys.has("ArrowDown")) -
          Number(keys.has("KeyW") || keys.has("ArrowUp"));
      walker.step(
        dt,
        {
          x: Math.cos(yaw) * x + Math.sin(yaw) * z,
          z: -Math.sin(yaw) * x + Math.cos(yaw) * z,
          sprint: keys.has("ShiftLeft"),
          jump: keys.has("Space") || jumpTap,
        },
        ground,
      );
      jumpTap = false;
    }
    applyPose(time, dt);
  }
  (el("time") as HTMLInputElement).value = String(time % 3);
  renderer.render(scene, camera);
}
layout();
applyPose(0);
requestAnimationFrame(frame);
Object.defineProperty(window, "characterStudy", {
  get: () => ({
    time,
    view,
    model,
    motion,
    frozen,
    pose: JSON.parse(JSON.stringify(current.pose)),
    x: walker.x,
    z: walker.z,
    y: walker.y,
    speed: walker.speed,
    jumps: walker.jumps,
    collisions: walker.collisions,
    drawCalls: renderer.info.render.calls,
    triangles: renderer.info.render.triangles,
  }),
});
