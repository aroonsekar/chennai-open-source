import * as T from "three";
import { Streamer } from "../world/streaming/streamer";
import { WorldLighting } from "../world/rendering/lighting";
import type { Manifest } from "../world/types";
import { Network, guidance, type NetworkData, type Point } from "./network";
import { ChennaiRide } from "./ride";
import { Vehicle, type Controls } from "./vehicle";
import { RoadSurface } from "./surface";
import { DrivingInput } from "./input";
import { createActors } from "./actors";
import "../style.css";
import "./play.css";
const el = (id: string) => document.getElementById(id)!;
document.querySelector("#app")!.innerHTML =
  `<div id="view"></div><header><div class="brand">POLAM <i>Right!</i><small>YOUR LITTLE CHENNAI RIDE</small></div><nav><a href="/world.html">Explore map</a><label class="quality">View <select id="quality" aria-label="Graphics quality"><option value="low">Low</option><option value="medium">Medium</option></select></label><button id="pause" aria-label="Pause game">II</button></nav></header><section class="objective"><span id="phase">VANAKKAM, CHENNAI</span><h1 id="place">Getting your auto ready…</h1><p><span id="distance"></span> <span id="status">Loading mapped streets</span></p></section><aside><canvas id="map" width="220" height="220" aria-label="North-up map: gold route, green auto, orange passenger stop"></canvas><div class="stats"><b id="money">₹0</b><span id="trips">0 trips completed</span></div></aside><div id="toast" role="status"></div><footer><div id="prompt">A calm ride through real Chennai streets.</div><button id="action" disabled>Loading streets…</button><div class="help">WASD / arrows · Space brake · E interact · R unstuck · P pause</div><button id="reset" disabled>↺ Back to road</button></footer><div class="touch"><div><button data-key="left" aria-label="Steer left">‹</button><button data-key="right" aria-label="Steer right">›</button></div><div><button data-key="back" aria-label="Reverse">REV</button><button data-key="brake" aria-label="Brake">STOP</button><button data-key="forward" aria-label="Accelerate">GO ↑</button></div></div><div id="overlay" hidden><h2>A little breather</h2><p>Chennai will be right here.</p><button id="resume">Continue ride</button></div><a class="attribution" href="https://www.openstreetmap.org/copyright" target="_blank">© OpenStreetMap contributors</a>`;
async function loadNetwork(): Promise<NetworkData> {
  const compressed = typeof DecompressionStream !== "undefined",
    r = await fetch(`/world/gameplay/network.json${compressed ? ".gz" : ""}`);
  if (!r.ok) throw Error("Could not load Chennai roads. Please reload.");
  if (!compressed) return r.json();
  const bytes = await r.arrayBuffer(),
    s = new Uint8Array(bytes);
  return s[0] === 31 && s[1] === 139
    ? new Response(
        new Blob([bytes]).stream().pipeThrough(new DecompressionStream("gzip")),
      ).json()
    : JSON.parse(new TextDecoder().decode(bytes));
}
async function boot() {
  const [data, response] = await Promise.all([
    loadNetwork(),
    fetch("/world/manifest.json"),
  ]);
  if (!response.ok) throw Error("Could not load Chennai map. Please reload.");
  const manifest: Manifest = await response.json(),
    network = new Network(data);
  let saved: unknown = null,
    quality = "low",
    storageOK = true;
  try {
    saved = JSON.parse(
      localStorage.getItem("polam-chennai-save-v1") ??
        localStorage.getItem("polam-save") ??
        "null",
    );
    quality =
      localStorage.getItem("polam-chennai-quality") === "medium"
        ? "medium"
        : "low";
  } catch {
    storageOK = false;
  }
  const ride = new ChennaiRide(network, saved),
    vehicle = new Vehicle(data.spawn),
    scene = new T.Scene();
  scene.background = new T.Color("#c9dcd7");
  const renderer = new T.WebGLRenderer({ antialias: true });
  renderer.outputColorSpace = T.SRGBColorSpace;
  el("view").append(renderer.domElement);
  const camera = new T.PerspectiveCamera(55, 1, 0.1, 2400),
    lighting = new WorldLighting(scene, renderer),
    stream = new Streamer(scene, manifest),
    surface = new RoadSurface(data.origin, data.boundary),
    actors = createActors(scene);
  let rx = vehicle.x,
    rz = vehicle.z,
    paused = false,
    last = 0,
    lastHud = 0,
    lastStream = 0,
    streamBusy = false,
    noticeUntil = 0,
    replans = 0,
    lastReplan = 0,
    rebases = 0,
    lastSurfaceRevision = -1,
    ready = false;
  const origin = () => [data.origin[0] + rx, data.origin[1] - rz];
  stream.anchor = origin();
  stream.detailRadius = 200;
  stream.vegetation = quality === "medium";
  stream.shadowCasters = quality === "medium";
  lighting.setQuality(quality);
  renderer.setPixelRatio(
    Math.min(devicePixelRatio, quality === "medium" ? 1.3 : 1),
  );
  const look = new T.Vector3(),
    desired = new T.Vector3(),
    inputState: Controls = {
      forward: false,
      back: false,
      left: false,
      right: false,
      brake: false,
    };
  const history: { x: number; z: number; y: number; yaw: number }[] = [];
  let lastSafeDistance = 0;
  function toast(text: string) {
    el("toast").textContent = text;
    noticeUntil = performance.now() + 5500;
  }
  function pause(value: boolean) {
    paused = value;
    input.enabled = !value && ready;
    input.clear();
    vehicle.speed = 0;
    el("overlay").hidden = !value;
    el("pause").textContent = value ? "▶" : "II";
    last = 0;
  }
  function interact() {
    if (paused || !ready) return;
    const result = ride.interact(
      vehicle.x,
      vehicle.z,
      vehicle.speed,
      vehicle.y,
    );
    if (result === "boarded")
      toast(`Passenger aboard. ${ride.stop.name} — ₹${ride.fare}.`);
    else if (result === "paid") {
      try {
        localStorage.setItem(
          "polam-chennai-save-v1",
          JSON.stringify(ride.save),
        );
      } catch {
        storageOK = false;
      }
      toast(
        `Nandri! +₹${ride.fare}.${storageOK ? " Another passenger will be ready shortly." : " Saving is unavailable in this browser."}`,
      );
    } else toast("Stop inside the gold circle to pick up or drop off.");
  }
  function reset() {
    if (paused || !ready) return;
    const safe = history[Math.max(0, history.length - 4)];
    if (safe) {
      vehicle.x = safe.x;
      vehicle.z = safe.z;
      vehicle.y = safe.y;
      vehicle.yaw = safe.yaw;
      history.splice(Math.max(0, history.length - 3));
    }
    vehicle.speed = 0;
    vehicle.steer = 0;
    input.clear();
    ride.navigate(vehicle.x, vehicle.z, vehicle.y);
    toast("Back to your recent safe road position. Take your time.");
  }
  const input = new DrivingInput({
    interact,
    reset,
    pause: () => pause(!paused),
    blur: () => pause(true),
  });
  input.enabled = false;
  el("action").onclick = interact;
  el("reset").onclick = reset;
  el("pause").onclick = () => pause(!paused);
  el("resume").onclick = () => pause(false);
  const qualitySelect = el("quality") as HTMLSelectElement;
  qualitySelect.value = quality;
  qualitySelect.onchange = () => {
    quality = qualitySelect.value;
    input.clear();
    stream.vegetation = quality === "medium";
    stream.shadowCasters = quality === "medium";
    lighting.setQuality(quality);
    renderer.setPixelRatio(
      Math.min(devicePixelRatio, quality === "medium" ? 1.3 : 1),
    );
    try {
      localStorage.setItem("polam-chennai-quality", quality);
    } catch {}
    void updateStream();
  };
  async function updateStream() {
    if (streamBusy) return;
    streamBusy = true;
    try {
      await stream.update(
        data.origin[0] + vehicle.x,
        data.origin[1] - vehicle.z,
        quality === "medium" ? 1 : 0.5,
      );
      surface.sync(stream.loaded.keys(), stream.cache);
      lastSurfaceRevision = stream.revision;
    } finally {
      streamBusy = false;
    }
  }
  function resize() {
    camera.aspect = innerWidth / innerHeight;
    camera.updateProjectionMatrix();
    renderer.setSize(innerWidth, innerHeight);
  }
  window.addEventListener("resize", resize);
  document.addEventListener("visibilitychange", () => {
    last = 0;
  });
  resize();
  await updateStream();
  if (stream.errors.length) throw Error(stream.errors.join("; "));
  const spawnHeight = surface.height(vehicle.x, vehicle.z, 0);
  if (spawnHeight === null)
    throw Error("The starting road did not load. Please reload.");
  vehicle.y = spawnHeight;
  history.push({ x: vehicle.x, z: vehicle.z, y: vehicle.y, yaw: vehicle.yaw });
  ride.navigate(vehicle.x, vehicle.z, vehicle.y);
  ready = true;
  input.enabled = !paused;
  el("reset").removeAttribute("disabled");
  el("action").removeAttribute("disabled");
  const canvas = el("map") as HTMLCanvasElement,
    ctx = canvas.getContext("2d")!;
  function minimap() {
    const size = 220,
      scale = 0.48,
      c = 110;
    ctx.fillStyle = "#eee6ce";
    ctx.fillRect(0, 0, size, size);
    ctx.lineCap = "round";
    const px = (x: number) => c + (x - vehicle.x) * scale,
      pz = (z: number) => c + (z - vehicle.z) * scale;
    ctx.strokeStyle = "#a1aaa0";
    for (const i of network.nearby(vehicle.x, vehicle.z, 240)) {
      const [a, b, w] = data.edges[i],
        p = data.nodes[a],
        q = data.nodes[b];
      ctx.lineWidth = Math.max(1, data.ways[w].width * scale * 0.6);
      ctx.beginPath();
      ctx.moveTo(px(p[0]), pz(p[1]));
      ctx.lineTo(px(q[0]), pz(q[1]));
      ctx.stroke();
    }
    if (ride.route) {
      ctx.strokeStyle = "#d99429";
      ctx.lineWidth = 3.5;
      ctx.beginPath();
      ride.route.points.forEach((p, i) =>
        i ? ctx.lineTo(px(p[0]), pz(p[1])) : ctx.moveTo(px(p[0]), pz(p[1])),
      );
      ctx.stroke();
    }
    ctx.fillStyle = "#c6752d";
    ctx.beginPath();
    ctx.arc(
      Math.max(8, Math.min(212, px(ride.stop.xy[0]))),
      Math.max(8, Math.min(212, pz(ride.stop.xy[1]))),
      5,
      0,
      Math.PI * 2,
    );
    ctx.fill();
    ctx.save();
    ctx.translate(c, c);
    ctx.rotate(-vehicle.yaw);
    ctx.fillStyle = "#1c5d4a";
    ctx.strokeStyle = "#fff8df";
    ctx.lineWidth = 2;
    ctx.beginPath();
    ctx.moveTo(0, -9);
    ctx.lineTo(-6, 6);
    ctx.lineTo(6, 6);
    ctx.closePath();
    ctx.fill();
    ctx.stroke();
    ctx.restore();
    ctx.fillStyle = "#30584b";
    ctx.font = "bold 12px sans-serif";
    ctx.fillText("N ↑", 10, 18);
  }
  function hud(now: number) {
    const d = Math.hypot(
        vehicle.x - ride.stop.xy[0],
        vehicle.z - ride.stop.xy[1],
      ),
      nav = ride.route ? guidance(ride.route, vehicle.x, vehicle.z, 12) : null;
    if (nav && nav.offRoute > 14 && now - lastReplan > 1800) {
      ride.navigate(vehicle.x, vehicle.z, vehicle.y);
      lastReplan = now;
      replans++;
    }
    el("phase").textContent =
      ride.phase === "pickup"
        ? "01 / PICK UP A PASSENGER"
        : ride.phase === "riding"
          ? "02 / ENJOY THE RIDE"
          : "NANDRI / RIDE COMPLETE";
    el("place").textContent = ride.stop.name;
    el("distance").textContent =
      `${Math.round(nav?.distance ?? d)} m · ${ride.stop.area}`;
    el("status").textContent =
      ride.phase === "riding" ? " · Passenger aboard" : "";
    el("money").textContent = `₹${ride.save.earnings}`;
    el("trips").textContent = `${ride.save.trips} trips completed`;
    const close =
        d <= 5 && Math.abs(vehicle.y - (ride.stop.height ?? 0.12)) <= 1,
      slow = Math.abs(vehicle.speed) <= 0.65;
    el("prompt").textContent =
      ride.phase === "paid"
        ? "Fare received. Take a breath."
        : close
          ? slow
            ? "Ready when you are."
            : "Brake gently to stop here."
          : stream.pending.size
            ? "Loading nearby streets…"
            : "Follow the gold route. No rush.";
    el("action").textContent =
      ride.phase === "paid"
        ? "Fare received ✓"
        : ride.phase === "pickup"
          ? "Pick up · E"
          : `Drop off · ₹${ride.fare} · E`;
    (el("action") as HTMLButtonElement).disabled = ride.phase === "paid";
    el("action").classList.toggle(
      "ready",
      close && slow && ride.phase !== "paid",
    );
    el("toast").style.opacity = now < noticeUntil ? "1" : "0";
    minimap();
  }
  let aim: Point = [...ride.stop.xy],
    passengerStop = -1,
    passengerOffset: Point = [0, 0];
  function frame(now: number) {
    requestAnimationFrame(frame);
    const dt = last ? Math.min((now - last) / 1000, 0.05) : 0;
    last = now;
    if (document.hidden) return;
    if (lastSurfaceRevision !== stream.revision) {
      surface.sync(stream.loaded.keys(), stream.cache);
      lastSurfaceRevision = stream.revision;
    }
    if (!paused) {
      vehicle.step(dt, input.read(inputState), surface);
      if (ride.update(dt)) ride.navigate(vehicle.x, vehicle.z, vehicle.y);
      if (vehicle.distance - lastSafeDistance > 4) {
        history.push({
          x: vehicle.x,
          z: vehicle.z,
          y: vehicle.y,
          yaw: vehicle.yaw,
        });
        if (history.length > 40) history.shift();
        lastSafeDistance = vehicle.distance;
      }
    }
    if (Math.hypot(vehicle.x - rx, vehicle.z - rz) > 1200) {
      const dx = vehicle.x - rx,
        dz = vehicle.z - rz;
      rx = vehicle.x;
      rz = vehicle.z;
      camera.position.x -= dx;
      camera.position.z -= dz;
      stream.anchor = origin();
      stream.apply();
      rebases++;
    }
    if (now - lastStream > 350) {
      void updateStream();
      lastStream = now;
    }
    actors.auto.position.set(vehicle.x - rx, vehicle.y, vehicle.z - rz);
    actors.auto.rotation.y = vehicle.yaw;
    actors.onboard.visible = ride.phase === "riding";
    actors.passenger.visible = ride.phase === "pickup";
    if (passengerStop !== ride.target) {
      passengerStop = ride.target;
      const edge = data.edges.find(
        (e) =>
          e[2] === ride.stop.way &&
          (e[0] === ride.stop.node || e[1] === ride.stop.node),
      );
      if (edge) {
        const a = data.nodes[edge[0]],
          b = data.nodes[edge[1]],
          dx = b[0] - a[0],
          dz = b[1] - a[1],
          length = Math.hypot(dx, dz);
        passengerOffset = [(dz / length) * 1.7, (-dx / length) * 1.7];
      }
    }
    const stop = ride.stop,
      stopY = surface.height(stop.xy[0], stop.xy[1], 0) ?? 0.12;
    actors.marker.position.set(stop.xy[0] - rx, stopY + 0.12, stop.xy[1] - rz);
    actors.marker.visible = ride.phase !== "paid";
    actors.passenger.position.set(
      stop.xy[0] - rx + passengerOffset[0],
      stopY,
      stop.xy[1] - rz + passengerOffset[1],
    );
    actors.beam.position.y = 3 + (paused ? 0 : Math.sin(now * 0.002) * 0.25);
    if (now - lastHud > 100) {
      hud(now);
      aim = ride.route
        ? guidance(ride.route, vehicle.x, vehicle.z, 12).next
        : stop.xy;
      lastHud = now;
    }
    actors.arrow.rotation.y =
      Math.atan2(vehicle.x - aim[0], vehicle.z - aim[1]) - vehicle.yaw;
    actors.arrow.visible = ride.phase !== "paid";
    const zoom = Math.max(1, Math.min(1.45, 0.85 / camera.aspect)),
      back = 15 * zoom,
      cx = vehicle.x + Math.sin(vehicle.yaw) * back,
      cz = vehicle.z + Math.cos(vehicle.yaw) * back;
    let high = vehicle.y + 11 * zoom;
    for (let i = 2; i <= 5; i++) {
      const t = i / 5,
        roof = surface.roof(
          vehicle.x + (cx - vehicle.x) * t,
          vehicle.z + (cz - vehicle.z) * t,
        );
      if (roof > vehicle.y + 3)
        high = Math.max(high, vehicle.y + 2 + (roof - vehicle.y + 1) / t);
    }
    desired.set(cx - rx, Math.min(vehicle.y + 55, high), cz - rz);
    camera.position.lerp(desired, 1 - Math.exp(-5 * Math.max(dt, 0.016)));
    look.set(vehicle.x - rx, vehicle.y + 1.4, vehicle.z - rz);
    camera.lookAt(look);
    lighting.prepare(
      look,
      stream.anchor,
      camera.position.distanceTo(look),
      stream.revision,
      false,
    );
    renderer.info.reset();
    renderer.render(scene, camera);
  }
  camera.position.set(
    Math.sin(vehicle.yaw) * 15,
    vehicle.y + 11,
    Math.cos(vehicle.yaw) * 15,
  );
  toast(
    "Vanakkam! Your first passenger is just ahead. Stop in the gold circle and press E.",
  );
  hud(performance.now());
  requestAnimationFrame(frame);
  Object.defineProperty(window, "polamChennai", {
    get: () => ({
      x: vehicle.x,
      z: vehicle.z,
      y: vehicle.y,
      yaw: vehicle.yaw,
      speed: vehicle.speed,
      distanceTravelled: vehicle.distance,
      collisions: vehicle.collisions,
      phase: ride.phase,
      target: { ...ride.stop, xy: [...ride.stop.xy] },
      save: { ...ride.save },
      fare: ride.fare,
      route: ride.route
        ? {
            length: ride.route.length,
            points: ride.route.points.map((p) => [...p]),
          }
        : null,
      paused,
      pointers: input.pointers.size,
      held: [...input.keys],
      quality,
      resident: stream.loaded.size,
      pending: stream.pending.size,
      errors: [...stream.errors],
      drawCalls: renderer.info.render.calls,
      triangles: renderer.info.render.triangles,
      rebases,
      replans,
      onboardVisible: actors.onboard.visible,
      passengerVisible: actors.passenger.visible,
      origin: [...data.origin],
      source: "Pinned OpenStreetMap Chennai world; no fictional road grid",
    }),
  });
}
boot().catch((error) => {
  el("place").textContent = "Could not start the ride";
  el("status").textContent = String(error);
  el("prompt").textContent = "Please reload. Your saved earnings are kept.";
  console.error(error);
});
