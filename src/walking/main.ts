import * as T from "three";
import { Streamer } from "../world/streaming/streamer";
import type { Manifest } from "../world/types";
import { Network, guidance, type NetworkData } from "../driving/network";
import { ChennaiRide } from "../driving/ride";
import { Walker, BODY } from "./controller";
import { WalkingGround } from "./ground";
import { WalkInput } from "./input";
import { Courier } from "./character";
import { StreetInk } from "./ink";
import "./style.css";
const el = (id: string) => document.getElementById(id)!;
document.querySelector("#app")!.innerHTML =
  `<div id="view"></div><header><a href="/world.html">POLAM <b>Right!</b><small>CHENNAI, ON FOOT</small></a><nav><label>Detail <select id="quality"><option value="low">Low</option><option value="medium">Medium</option><option value="high">High</option></select></label><button id="pause" aria-label="Pause">II</button></nav></header><aside><canvas id="map" width="180" height="180" aria-label="North-up street map and delivery route"></canvas><span id="place">Triplicane</span></aside><section id="task"><span class="eyebrow" id="phase">VANAKKAM, CHENNAI</span><h1 id="destination">Getting your satchel ready…</h1><p id="prompt">Loading the neighbourhood.</p><button id="action" disabled>Collect letter · E</button><div id="totals">₹0 · 0 deliveries</div></section><div id="toast" role="status"></div><footer><span>WASD / arrows · Shift run · Space jump · Drag look · Scroll zoom</span><button id="reset" disabled>↺ Unstuck</button><a href="/world.html">Explore map ↗</a></footer><div id="touch"><div id="stick" aria-label="Movement joystick"><div id="knob"></div></div><div id="touch-actions"><button data-hold="sprint">RUN</button><button data-hold="jump">JUMP</button></div></div><div id="overlay" hidden><h2>A little breather.</h2><p>Your letters can wait.</p><button id="resume">Continue walking</button></div><a class="attribution" href="https://www.openstreetmap.org/copyright">© OpenStreetMap contributors</a>`;
async function loadData(): Promise<NetworkData> {
  const gz = typeof DecompressionStream !== "undefined",
    r = await fetch(`/world/gameplay/network.json${gz ? ".gz" : ""}`);
  if (!r.ok) throw Error("Navigation could not load");
  if (!gz) return r.json();
  const b = await r.arrayBuffer(),
    s = new Uint8Array(b);
  return s[0] === 31 && s[1] === 139
    ? new Response(
        new Blob([b]).stream().pipeThrough(new DecompressionStream("gzip")),
      ).json()
    : JSON.parse(new TextDecoder().decode(b));
}
async function boot() {
  const [data, m] = await Promise.all([
    loadData(),
    fetch("/world/manifest.json"),
  ]);
  if (!m.ok) throw Error("Map could not load");
  const manifest: Manifest = await m.json();
  let save: unknown = null,
    quality = "low";
  try {
    save = JSON.parse(localStorage.getItem("polam-walking-save-v1") ?? "null");
    quality = localStorage.getItem("polam-walking-quality") ?? "low";
  } catch {}
  if (!["low", "medium", "high"].includes(quality)) quality = "low";
  const scene = new T.Scene();
  scene.background = new T.Color("#c8ded6");
  scene.fog = new T.Fog("#c8ded6", 90, 210);
  const renderer = new T.WebGLRenderer({ antialias: true });
  renderer.setPixelRatio(
    Math.min(
      devicePixelRatio,
      quality === "low" ? 1 : quality === "medium" ? 1.3 : 1.5,
    ),
  );
  renderer.outputColorSpace = T.SRGBColorSpace;
  renderer.toneMapping = T.ACESFilmicToneMapping;
  renderer.toneMappingExposure = 1.12;
  el("view").append(renderer.domElement);
  scene.add(new T.HemisphereLight("#fff6db", "#617a73", 2.2));
  const sun = new T.DirectionalLight("#fff1c9", 2.7);
  sun.position.set(-50, 90, 30);
  scene.add(sun);
  const camera = new T.PerspectiveCamera(
      48,
      innerWidth / innerHeight,
      0.08,
      300,
    ),
    stream = new Streamer(scene, manifest),
    ground = new WalkingGround(data.origin, data.boundary),
    network = new Network(data),
    ride = new ChennaiRide(network, save),
    walker = new Walker(data.spawn.x, data.spawn.z),
    courier = new Courier(scene),
    ink = new StreetInk(scene);
  let rx = walker.x,
    rz = walker.z,
    paused = false,
    ready = false,
    last = 0,
    lastHud = 0,
    lastStream = 0,
    busy = false,
    surfaceRevision = -1,
    noticeUntil = 0,
    rebases = 0,
    frameCount = 0,
    frameSum = 0,
    frameTimes: number[] = [],
    readyMs = performance.now(),
    jumpTap = false;
  let history: { x: number; z: number; y: number; yaw: number }[] = [];
  let historyDistance = 0,
    animatedDistance = 0;
  const anchor = () => [data.origin[0] + rx, data.origin[1] - rz];
  stream.anchor = anchor();
  stream.detailRadius =
    quality === "low" ? 160 : quality === "medium" ? 260 : 400;
  stream.detailCellSize = 80;
  stream.vegetation = true;
  stream.shadowCasters = false;
  const look = new T.Vector3(),
    desired = new T.Vector3();
  function toast(s: string) {
    el("toast").textContent = s;
    noticeUntil = performance.now() + 4500;
  }
  function pause(value: boolean) {
    jumpTap = false;
    paused = value;
    input.enabled = ready && !value;
    input.clear();
    walker.stop();
    el("overlay").hidden = !value;
    last = 0;
  }
  function interact() {
    if (!ready || paused || ride.phase === "paid") return;
    if (!walker.grounded || Math.abs(walker.vy) > 0.1) {
      toast("Put your feet on the ground to deliver.");
      return;
    }
    const result = ride.interact(walker.x, walker.z, walker.speed, walker.y);
    if (result === "boarded")
      toast("Letter in your bag. Follow the gold route.");
    else if (result === "paid") {
      try {
        localStorage.setItem(
          "polam-walking-save-v1",
          JSON.stringify(ride.save),
        );
        toast(`Nandri! ₹${ride.fare} earned. Another letter is on its way.`);
      } catch {
        toast(`₹${ride.fare} earned. Browser saving is unavailable.`);
      }
    } else toast("Come closer to the letter marker and stop for a moment.");
  }
  function reset() {
    jumpTap = false;
    if (!ready || paused) return;
    const safe = history[Math.max(0, history.length - 4)];
    if (safe) {
      walker.x = safe.x;
      walker.z = safe.z;
      walker.y = safe.y;
      walker.yaw = safe.yaw;
      walker.vy = 0;
      walker.grounded = true;
      history = history.slice(0, Math.max(1, history.length - 3));
    }
    walker.stop();
    input.clear();
    ride.navigate(walker.x, walker.z, walker.y);
    toast("Back on safe ground.");
  }
  const input = new WalkInput(renderer.domElement, {
    interact,
    reset,
    pause: () => pause(!paused),
    blur: () => pause(true),
    jump: () => (jumpTap = true),
  });
  input.yaw = data.spawn.yaw;
  walker.yaw = input.yaw;
  el("pause").onclick = () => pause(!paused);
  el("resume").onclick = () => pause(false);
  el("action").onclick = interact;
  el("reset").onclick = reset;
  const select = el("quality") as HTMLSelectElement;
  select.value = quality;
  select.onchange = () => {
    quality = select.value;
    input.clear();
    renderer.setPixelRatio(
      Math.min(
        devicePixelRatio,
        quality === "low" ? 1 : quality === "medium" ? 1.3 : 1.5,
      ),
    );
    stream.detailRadius =
      quality === "low" ? 160 : quality === "medium" ? 260 : 400;
    try {
      localStorage.setItem("polam-walking-quality", quality);
    } catch {}
    void updateStream();
  };
  async function updateStream() {
    if (busy) return;
    busy = true;
    try {
      await stream.update(
        data.origin[0] + walker.x,
        data.origin[1] - walker.z,
        quality === "low" ? 0.5 : 1,
      );
      ground.sync(stream.loaded.keys(), stream.cache);
      surfaceRevision = stream.revision;
    } finally {
      busy = false;
    }
  }
  function resize() {
    camera.aspect = innerWidth / innerHeight;
    camera.updateProjectionMatrix();
    renderer.setSize(innerWidth, innerHeight);
  }
  window.addEventListener("resize", resize);
  resize();
  await updateStream();
  if (stream.errors.length) throw Error(stream.errors.join("; "));
  const h = ground.floor(walker.x, walker.z, 0.12);
  if (h === null) throw Error("Starting ground unavailable");
  walker.y = h;
  history.push({ x: walker.x, z: walker.z, y: h, yaw: walker.yaw });
  ride.navigate(walker.x, walker.z, walker.y);
  ready = true;
  input.enabled = !paused;
  el("action").removeAttribute("disabled");
  el("reset").removeAttribute("disabled");
  readyMs = performance.now() - readyMs;
  // Gold delivery marker: the courier collects mail, not passengers.
  const marker = new T.Group(),
    gold = new T.MeshBasicMaterial({ color: "#e5ae3e" }),
    ring = new T.Mesh(new T.TorusGeometry(1.7, 0.035, 4, 48), gold);
  ring.rotation.x = -Math.PI / 2;
  marker.add(ring);
  const letter = new T.Mesh(
    new T.BoxGeometry(0.55, 0.36, 0.06),
    new T.MeshToonMaterial({ color: "#fff5cf" }),
  );
  letter.position.y = 1.25;
  marker.add(letter);
  const crease = new T.LineSegments(
    new T.EdgesGeometry(letter.geometry),
    new T.LineBasicMaterial({ color: "#a87331" }),
  );
  letter.add(crease);
  scene.add(marker);
  const arrow = new T.Mesh(new T.ConeGeometry(0.11, 0.32, 3), gold);
  arrow.rotation.x = -Math.PI / 2;
  scene.add(arrow);
  const map = el("map") as HTMLCanvasElement,
    ctx = map.getContext("2d")!;
  function hud(now: number) {
    const d = Math.hypot(
        walker.x - ride.stop.xy[0],
        walker.z - ride.stop.xy[1],
      ),
      nav = ride.route ? guidance(ride.route, walker.x, walker.z, 8) : null;
    if (nav && nav.offRoute > 18 && now - lastReplan > 2000) {
      ride.navigate(walker.x, walker.z, walker.y);
      lastReplan = now;
    }
    el("phase").textContent =
      ride.phase === "pickup"
        ? "01 / A LETTER TO CARRY"
        : ride.phase === "riding"
          ? "02 / A LITTLE DELIVERY"
          : "NANDRI / DELIVERED";
    el("destination").textContent = ride.stop.name;
    el("place").textContent = ride.stop.area;
    el("prompt").textContent =
      ride.phase === "paid"
        ? "Take a breath. Your next letter will be here shortly."
        : `${Math.round(nav?.distance ?? d)} m · ${d <= 5 ? (walker.speed <= 0.65 ? "Ready when you are." : "Slow down to hand over the letter.") : "Follow the gold route. There is no rush."}`;
    el("action").textContent =
      ride.phase === "pickup"
        ? "Collect letter · E"
        : ride.phase === "riding"
          ? "Deliver letter · E"
          : "Delivered ✓";
    (el("action") as HTMLButtonElement).disabled = ride.phase === "paid";
    el("totals").textContent =
      `₹${ride.save.earnings} · ${ride.save.trips} deliveries`;
    el("toast").style.opacity = now < noticeUntil ? "1" : "0";
    const c = 90,
      s = 0.5,
      px = (x: number) => c + (x - walker.x) * s,
      pz = (z: number) => c + (z - walker.z) * s;
    ctx.fillStyle = "#f1ead5";
    ctx.fillRect(0, 0, 180, 180);
    ctx.lineCap = "round";
    ctx.strokeStyle = "#a8b5a9";
    ctx.lineWidth = 2;
    ctx.beginPath();
    for (const edge of network.nearby(walker.x, walker.z, 190)) {
      const [a, b] = data.edges[edge];
      ctx.moveTo(px(data.nodes[a][0]), pz(data.nodes[a][1]));
      ctx.lineTo(px(data.nodes[b][0]), pz(data.nodes[b][1]));
    }
    ctx.stroke();
    if (ride.route) {
      ctx.strokeStyle = "#cc8527";
      ctx.lineWidth = 3;
      ctx.beginPath();
      ride.route.points.forEach((p, i) =>
        i ? ctx.lineTo(px(p[0]), pz(p[1])) : ctx.moveTo(px(p[0]), pz(p[1])),
      );
      ctx.stroke();
    }
    ctx.fillStyle = "#d18a2d";
    ctx.beginPath();
    ctx.arc(
      Math.max(6, Math.min(174, px(ride.stop.xy[0]))),
      Math.max(6, Math.min(174, pz(ride.stop.xy[1]))),
      4,
      0,
      Math.PI * 2,
    );
    ctx.fill();
    ctx.save();
    ctx.translate(c, c);
    ctx.rotate(-walker.yaw);
    ctx.fillStyle = "#245b57";
    ctx.beginPath();
    ctx.moveTo(0, -7);
    ctx.lineTo(-5, 5);
    ctx.lineTo(5, 5);
    ctx.closePath();
    ctx.fill();
    ctx.restore();
    ctx.fillStyle = "#3b6158";
    ctx.font = "11px sans-serif";
    ctx.fillText("N ↑", 9, 15);
  }
  let lastReplan = 0;
  function frame(now: number) {
    requestAnimationFrame(frame);
    const dt = last ? Math.min((now - last) / 1000, 0.2) : 0,
      raw = last ? now - last : 0;
    last = now;
    if (document.hidden) return;
    if (raw > 0) {
      frameSum += raw;
      frameCount++;
      frameTimes.push(raw);
      if (frameTimes.length > 120) frameTimes.shift();
    }
    if (surfaceRevision !== stream.revision) {
      ground.sync(stream.loaded.keys(), stream.cache);
      surfaceRevision = stream.revision;
    }
    if (!paused) {
      const controls = input.read();
      controls.jump ||= jumpTap;
      jumpTap = false;
      walker.step(dt, controls, ground);
      if (ride.update(dt)) ride.navigate(walker.x, walker.z, walker.y);
      if (walker.grounded && walker.distance - historyDistance > 2) {
        history.push({
          x: walker.x,
          z: walker.z,
          y: walker.y,
          yaw: walker.yaw,
        });
        if (history.length > 25) history.shift();
        historyDistance = walker.distance;
      }
    }
    if (Math.hypot(walker.x - rx, walker.z - rz) > 1000) {
      const dx = walker.x - rx,
        dz = walker.z - rz;
      rx = walker.x;
      rz = walker.z;
      camera.position.x -= dx;
      camera.position.z -= dz;
      stream.anchor = anchor();
      stream.apply();
      rebases++;
    }
    if (now - lastStream > 400) {
      void updateStream();
      lastStream = now;
    }
    courier.root.position.set(walker.x - rx, walker.y, walker.z - rz);
    courier.root.rotation.y = walker.yaw;
    courier.carrying = ride.phase === "riding";
    courier.update(
      paused ? 0 : dt,
      paused ? 0 : walker.speed,
      walker.grounded,
      walker.vy,
      camera.position.distanceTo(look),
      now / 1000,
      walker.distance - animatedDistance,
    );
    animatedDistance = walker.distance;
    const floor = ground.floor(walker.x, walker.z, walker.y) ?? walker.y;
    courier.shadow.position.set(walker.x - rx, floor + 0.018, walker.z - rz);
    courier.shadow.scale.setScalar(1 + Math.max(0, walker.y - floor) * 0.3);
    const stop = ride.stop,
      sy =
        ground.floor(stop.xy[0], stop.xy[1], stop.height ?? 0.12) ??
        stop.height ??
        0.12;
    marker.position.set(stop.xy[0] - rx, sy + 0.035, stop.xy[1] - rz);
    marker.visible = ride.phase !== "paid";
    letter.position.y =
      (Math.hypot(walker.x - stop.xy[0], walker.z - stop.xy[1]) < 1.3
        ? 2.5
        : 1.2) +
      Math.sin(now * 0.003) * 0.08;
    letter.rotation.y = now * 0.0007;
    const next = ride.route
      ? guidance(ride.route, walker.x, walker.z, 8).next
      : stop.xy;
    arrow.position.set(walker.x - rx, walker.y + 2.12, walker.z - rz);
    arrow.rotation.set(
      -Math.PI / 2,
      0,
      Math.atan2(walker.x - next[0], walker.z - next[1]),
    );
    arrow.visible =
      ride.phase !== "paid" &&
      Math.hypot(walker.x - stop.xy[0], walker.z - stop.xy[1]) > 5;
    look.set(walker.x - rx, walker.y + 1.1, walker.z - rz);
    const zoom = input.zoom * (camera.aspect < 0.8 ? 1.15 : 1),
      cx = walker.x + Math.sin(input.yaw) * zoom,
      cz = walker.z + Math.cos(input.yaw) * zoom,
      cy = walker.y + 1.6 + zoom * 0.32;
    let fraction = 1;
    const cameraSteps = Math.ceil(zoom / 0.2);
    for (let i = 1; i <= cameraSteps; i++) {
      const t = i / cameraSteps;
      if (
        ground.blocked(
          walker.x + (cx - walker.x) * t,
          walker.z + (cz - walker.z) * t,
          walker.y + 1.1 + (cy - walker.y - 1.1) * t,
          0.18,
          0.18,
        )
      ) {
        fraction = Math.max(0.005, (i - 1) / cameraSteps);
        break;
      }
    }
    desired.set(
      walker.x - rx + (cx - walker.x) * fraction,
      walker.y + 1.1 + (cy - walker.y - 1.1) * fraction,
      walker.z - rz + (cz - walker.z) * fraction,
    );
    camera.position.lerp(desired, 1 - Math.exp(-12 * Math.max(dt, 0.016)));
    if (
      ground.blocked(
        camera.position.x + rx,
        camera.position.z + rz,
        camera.position.y,
        0.18,
        0.18,
      )
    )
      camera.position.copy(desired);
    camera.lookAt(look);
    // Avoid filling the view with the body when a wall compresses the camera.
    const cameraDistance = camera.position.distanceTo(look);
    if (cameraDistance < 1.3) courier.root.visible = false;
    else if (cameraDistance > 1.6) courier.root.visible = true;
    if (now - lastHud > 130) {
      ink.update(
        walker.x,
        walker.z,
        rx,
        rz,
        data.origin,
        stream.revision,
        stream.loaded.keys(),
        stream.cache,
      );
      hud(now);
      lastHud = now;
    }
    renderer.render(scene, camera);
  }
  camera.position.set(
    Math.sin(input.yaw) * input.zoom,
    walker.y + 3,
    Math.cos(input.yaw) * input.zoom,
  );
  hud(performance.now());
  toast("Vanakkam! Walk to the letter ahead. Press E to collect it.");
  requestAnimationFrame(frame);
  Object.defineProperty(window, "polamWalker", {
    get: () => ({
      x: walker.x,
      z: walker.z,
      y: walker.y,
      yaw: walker.yaw,
      speed: walker.speed,
      vy: walker.vy,
      grounded: walker.grounded,
      jumps: walker.jumps,
      distance: walker.distance,
      simulationSeconds: walker.simulationTime,
      collisions: walker.collisions,
      body: { ...BODY },
      phase: ride.phase,
      save: { ...ride.save },
      target: { ...ride.stop, xy: [...ride.stop.xy] },
      route: ride.route?.points.map((p) => [...p]),
      cameraYaw: input.yaw,
      cameraDistance: camera.position.distanceTo(look),
      cameraBlocked: ground.blocked(
        camera.position.x + rx,
        camera.position.z + rz,
        camera.position.y,
        0.12,
        0.1,
      ),
      zoom: input.zoom,
      lod: courier.lod,
      paused,
      keys: [...input.keys],
      pointers: input.pointers.size,
      quality,
      resident: stream.loaded.size,
      pending: stream.pending.size,
      collisionCells: ground.cells.size,
      rebases,
      errors: [...stream.errors],
      drawCalls: renderer.info.render.calls,
      triangles: renderer.info.render.triangles,
      fps: frameCount ? 1000 / (frameSum / frameCount) : 0,
      frameTimes: [...frameTimes],
      initialReadyMs: readyMs,
      characterHeight: BODY.height,
      characterVisible: courier.root.visible,
      carrying: courier.carrying,
    }),
  });
}
boot().catch((e) => {
  el("destination").textContent = "Could not load your walk";
  el("prompt").textContent = String(e);
  console.error(e);
});
