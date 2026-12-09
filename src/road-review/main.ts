import * as T from "three";
import { OrbitControls } from "three/addons/controls/OrbitControls.js";
import { Streamer } from "../world/streaming/streamer";
import { asphalt } from "../world/roads/materials";
import { shared } from "../world/rendering/sector";
import type { Manifest } from "../world/types";
import "./style.css";
const el = (id: string) => document.getElementById(id)!;
el("road-app").innerHTML =
  `<header><a href="/play.html">POLAM <b>Right!</b></a><span>STREET STUDY / 01</span><a href="/play.html">Walk in Chennai ↗</a></header><main id="view"></main><section><div class="eyebrow">THE CITY, AT STREET LEVEL</div><h1>Chennai streets.</h1><p>Paint, stone, weather and a little everyday wear.</p><label>Location<select id="site"></select></label><div class="row"><button data-view="street" class="selected">Street</button><button data-view="top">Overhead</button><button data-view="close">Close-up</button></div><label class="toggle"><input type="checkbox" id="details" checked> Road detail pass</label><p class="note">Drag to orbit · right-drag to pan · scroll to move closer.</p><div id="status">Loading roads…</div></section><aside id="stats"></aside><footer>OSM road geometry & mapped signal/crossing nodes. Paint, wear and median treatment are inferred.<a href="https://www.openstreetmap.org/copyright">© OpenStreetMap contributors</a></footer>`;
const renderer = new T.WebGLRenderer({
  antialias: true,
  preserveDrawingBuffer: true,
});
renderer.setPixelRatio(Math.min(devicePixelRatio, 1.25));
renderer.setSize(innerWidth, innerHeight);
renderer.toneMapping = T.ACESFilmicToneMapping;
renderer.toneMappingExposure = 1;
el("view").append(renderer.domElement);
const scene = new T.Scene();
scene.background = new T.Color("#cbdcd5");
scene.fog = new T.Fog("#cbdcd5", 250, 1000);
scene.add(new T.HemisphereLight("#fff9dc", "#788b88", 2));
const sun = new T.DirectionalLight("#fff2d4", 2.3);
sun.position.set(-60, 90, 30);
scene.add(sun);
const camera = new T.PerspectiveCamera(48, innerWidth / innerHeight, 0.1, 3000),
  controls = new OrbitControls(camera, renderer.domElement);
controls.enableDamping = true;
controls.minDistance = 2;
controls.maxDistance = 700;
controls.maxPolarAngle = Math.PI * 0.49;
let stream: Streamer,
  site: any,
  view = "street",
  enabled = true,
  ready = false,
  frameMs = 0,
  last = 0;
function framing() {
  const presets: Record<string, number[]> = {
    street: site?.camera ?? [20, 9, 25],
    top: [0.01, 90, 0],
    close: site?.closeCamera ?? [6, 3.2, 8],
  };
  camera.position.fromArray(presets[view]);
  controls.target.set(0, 0.5, 0);
  controls.update();
}
function apply() {
  if (!stream) return;
  for (const root of stream.loaded.values())
    root.traverse((o) => {
      if (o.name === "road-details") o.visible = enabled;
      if (o.name === "road-surfaces" && o instanceof T.Mesh)
        o.material = enabled ? asphalt : shared.surface;
    });
}
async function boot() {
  const manifest: Manifest = await fetch("/world/manifest.json").then((r) =>
      r.json(),
    ),
    sites = await fetch("/world/road-details/sites.json").then((r) => r.json());
  stream = new Streamer(scene, manifest);
  stream.detailRadius = 220;
  stream.vegetation = false;
  const select = el("site") as HTMLSelectElement;
  for (const [i, s] of sites.entries()) {
    const o = document.createElement("option");
    o.value = String(i);
    o.textContent = s.name;
    select.append(o);
  }
  let revision = 0;
  async function load() {
    const request = ++revision;
    ready = false;
    site = sites[Number(select.value) || 0];
    stream.clear();
    stream.anchor = site.xy;
    el("status").textContent = "Loading this street…";
    await stream.update(site.xy[0], site.xy[1], 0.55);
    if (request !== revision) return;
    framing();
    apply();
    ready = true;
    el("status").textContent =
      `${site.kind === "signals" ? "Mapped traffic-signal location" : site.kind === "medians" ? "Measured gap between mapped carriageways" : "Illustrative surface wear"} · ${stream.loaded.size} sectors`;
  }
  select.onchange = load;
  await load();
}
for (const b of document.querySelectorAll<HTMLButtonElement>("[data-view]"))
  b.onclick = () => {
    view = b.dataset.view!;
    document
      .querySelectorAll("[data-view]")
      .forEach((x) => x.classList.toggle("selected", x === b));
    framing();
  };
el("details").onchange = () => {
  enabled = (el("details") as HTMLInputElement).checked;
  apply();
};
window.addEventListener("resize", () => {
  camera.aspect = innerWidth / innerHeight;
  camera.updateProjectionMatrix();
  renderer.setSize(innerWidth, innerHeight);
});
function frame(t: number) {
  requestAnimationFrame(frame);
  if (document.hidden) {
    last = 0;
    return;
  }
  if (last) frameMs = frameMs * 0.95 + (t - last) * 0.05;
  last = t;
  controls.update();
  renderer.render(scene, camera);
  if (Math.floor(t / 300) !== Math.floor((t - 16) / 300))
    el("stats").textContent =
      `${(1000 / Math.max(1, frameMs)).toFixed(0)} FPS · ${renderer.info.render.calls} draws`;
}
requestAnimationFrame(frame);
boot().catch((e) => {
  el("status").textContent = String(e);
  console.error(e);
});
Object.defineProperty(window, "roadStudy", {
  get: () => {
    const stats: Record<string, number> = {};
    stream?.loaded.forEach((g) => {
      const r = g.getObjectByName("road-details");
      for (const [k, v] of Object.entries(r?.userData.stats ?? {}))
        stats[k] = (stats[k] ?? 0) + Number(v);
    });
    return {
      ready,
      site,
      view,
      enabled,
      stats,
      drawCalls: renderer.info.render.calls,
      triangles: renderer.info.render.triangles,
      frameMs,
      loaded: stream?.loaded.size,
      errors: stream?.errors,
      warnings: stream?.roadDetailWarnings,
    };
  },
});
