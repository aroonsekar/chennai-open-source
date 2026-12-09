import * as T from "three";
import { OrbitControls } from "three/addons/controls/OrbitControls.js";
import { Streamer } from "./streaming/streamer";
import { rebaseOrigin } from "./geo/origin";
import { project, unproject } from "./geo/projection";
import type { InferredManifest } from "./inferred/geometry";
import type { Manifest } from "./types";
import { stMarysData } from "./landmarks/st-marys";
import { senateData } from "./landmarks/senate";
import { museumData } from "./landmarks/museum";
import { WorldLighting } from "./rendering/lighting";
import focus from "./geo/focus.json";
import "./world.css";
const app = document.getElementById("world-app")!;
app.innerHTML = `<div id="canvas"></div><header><a href="/">POLAM <em>Right!</em></a><span>CHENNAI / FIELD ATLAS</span><b>01</b></header><section id="panel"><div class="eyebrow">A CITY, IN ITS OWN PLACE</div><h1>Explore Chennai.</h1><a class="play-link" href="/play.html">Walk through Chennai ↗</a><p>Real streets. Real footprints.<br>A miniature view of the city by the sea.</p><label>Neighbourhood<select id="neighbourhood"></select></label><label>Landmark<select id="landmark"><option value="">Choose an OSM landmark</option></select></label><div class="row"><button data-area="t-nagar">T. Nagar</button><button data-area="mylapore">Mylapore</button><button data-area="vadapalani">Vadapalani</button></div><label>View<select id="mode"><option value="orbit">Orbit · drag to look around</option><option value="fly">Free fly · WASD / Q E</option><option value="top">North-up map</option></select></label><label>Quality<select id="quality"><option value="low" selected>Low · compact view</option><option value="medium">Medium · nearby sectors</option><option value="high">High · extended view</option></select></label><details><summary>Geographic inspection</summary><label>Sector<select id="sector"></select></label><label class="check"><input type="checkbox" id="roads">Road centreline overlay</label><label class="check"><input type="checkbox" id="footprints">Building footprint overlay</label><label class="check"><input type="checkbox" id="bounds">Sector boundaries</label><label class="check"><input type="checkbox" id="inferred">Inferred footprint pilot · blue</label><a href="/world/inferred/south-01/" target="_blank">Pilot evidence ↗</a><p id="inferred-note" class="disclaimer" hidden>Unverified machine detections in the southern band; illustrative 6 m heights. <a href="https://docs.overturemaps.org/attribution/" target="_blank">Overture / Google Open Buildings · CC BY 4.0 / ODbL</a>.</p><a href="/world/focus/" target="_blank">Version 1 · area coverage & comparisons ↗</a><br><a href="/world/coverage.html" target="_blank">All retained geographic evidence ↗</a><br><a href="/world/priority-landmarks.json" target="_blank">Landmark source audit ↗</a><br><a href="/world/road-review/" target="_blank">Road connectivity review ↗</a><br><a href="/world/road-review/south-01/" target="_blank">Southern road-network audit ↗</a><br><a href="/world/museum-study/" target="_blank">Museum Theatre comparison ↗</a><br><a href="/world/st-marys-study/" target="_blank">St Mary’s Church comparison ↗</a><br><a href="/world/senate-study/" target="_blank">Senate House comparison ↗</a><br><a href="/world/expansion/south-01/" target="_blank">Southern extension source audit ↗</a><br><a href="/world/expansion/south-02/" target="_blank">Second southern band evidence ↗</a><br><a href="/world/expansion/boundary-halo-01/" target="_blank">Boundary completion evidence ↗</a><br><a href="/world/footprint-conflicts/south-01/" target="_blank">Southern source-conflict review ↗</a><br><a href="/world/footprint-audit/south-01/" target="_blank">Southern footprint provenance audit ↗</a></details><div class="coverage">CENTRAL CHENNAI · 16 AREAS</div><p class="disclaimer">OSM geometry; building heights, road widths and vertical road profiles may be inferred. Landmark architecture is not yet verified.</p></section><aside><div id="coordinates">Loading geographic data…</div><div id="perf"></div><div id="loading" role="status"></div></aside><footer><span>Drag orbit · right-drag pan · scroll zoom · WASD move · Shift faster</span><a href="https://www.openstreetmap.org/copyright" target="_blank">© OpenStreetMap contributors · ODbL</a></footer><button id="toggle">☰ Explore</button>`;
const el = (id: string) => document.getElementById(id)!;
const select = (id: string) => el(id) as HTMLSelectElement;
async function boot() {
  const response = await fetch("/world/manifest.json");
  if (!response.ok)
    throw Error("World data missing. Run the geographic pipeline first.");
  const manifest: Manifest = await response.json();
  document.querySelector(".coverage")!.textContent = focus.title.toUpperCase();
  for (const area of focus.areas) {
    const option = document.createElement("option");
    option.value = area.id;
    option.textContent = area.name.split(" (source:")[0];
    select("neighbourhood").append(option);
  }
  select("neighbourhood").value = "mylapore";
  const scene = new T.Scene();
  scene.background = new T.Color("#c9dcd7");
  const renderer = new T.WebGLRenderer({
    antialias: true,
    preserveDrawingBuffer: true,
  });
  renderer.setPixelRatio(Math.min(devicePixelRatio, 0.6));
  renderer.setSize(innerWidth, innerHeight);
  renderer.outputColorSpace = T.SRGBColorSpace;
  el("canvas").append(renderer.domElement);
  const lighting = new WorldLighting(scene, renderer);
  const perspective = new T.PerspectiveCamera(
    45,
    innerWidth / innerHeight,
    1,
    30000,
  );
  const ortho = new T.OrthographicCamera(-1000, 1000, 1000, -1000, 1, 30000);
  let camera: T.PerspectiveCamera | T.OrthographicCamera = perspective;
  let controls = new OrbitControls(camera, renderer.domElement);
  controls.enableDamping = true;
  controls.maxPolarAngle = Math.PI * 0.49;
  controls.minDistance = 30;
  controls.maxDistance = 18000;
  const stream = new Streamer(scene, manifest);
  stream.indexGeometry =
    new URLSearchParams(location.search).get("geometry") !== "expanded";
  stream.vegetation = false;
  let anchor = project(focus.default[0], focus.default[1]);
  stream.anchor = anchor;
  perspective.position.set(600, 850, 950);
  controls.target.set(0, 0, 0);
  let mode = "orbit",
    radius = 0.5,
    paused = false,
    only: string | undefined,
    validation = false,
    frameTimes: number[] = [];
  const keys = new Set<string>();
  let last = 0,
    lastStream = 0,
    lastStats = 0;
  let frames = 0,
    originRebases = 0,
    lastRebaseDriftM = 0;
  const landmarks = [
    ...manifest.landmarks.filter(
      (l) => l.id !== senateData.source_id && l.id !== stMarysData.source_id,
    ),
    museumData.landmark,
    senateData.landmark,
    stMarysData.landmark,
  ].sort((a, b) => a.name.localeCompare(b.name));
  const featuredGroup = document.createElement("optgroup");
  featuredGroup.label = "Chennai highlights";
  const allGroup = document.createElement("optgroup");
  allGroup.label = "All mapped places";
  for (const l of landmarks) {
    const option = document.createElement("option");
    option.value = l.id;
    option.textContent = l.display_name ?? l.name;
    option.disabled = l.inside_generated_core === false;
    if (option.disabled) option.textContent += " · outside loaded coverage";
    (l.featured ? featuredGroup : allGroup).append(option);
  }
  select("landmark").append(featuredGroup, allGroup);
  for (const s of manifest.sectors) {
    const option = document.createElement("option");
    option.value = s.id;
    option.textContent = `${s.id} · ${s.buildings} footprints`;
    select("sector").append(option);
  }
  function replaceControls() {
    controls.dispose();
    controls = new OrbitControls(camera, renderer.domElement);
    controls.enableDamping = true;
    controls.maxPolarAngle = Math.PI * 0.49;
    controls.minDistance = 30;
    controls.maxDistance = 18000;
  }
  async function go(x: number, y: number, altitude = 850) {
    anchor = [x, y];
    stream.anchor = anchor;
    controls.target.set(0, 0, 0);
    camera.position.set(
      mode === "top" ? 0 : altitude * 0.65,
      altitude,
      mode === "top" ? 0.01 : altitude,
    );
    camera.lookAt(0, 0, 0);
    only = undefined;
    await stream.update(x, y, radius);
    stream.apply();
  }
  function setMode(value: string) {
    mode = value;
    const target = controls.target.clone();
    const world = [anchor[0] + target.x, anchor[1] - target.z];
    camera = value === "top" ? ortho : perspective;
    replaceControls();
    select("mode").value = value;
    void go(world[0], world[1], value === "top" ? 3000 : 850);
    resize();
  }
  select("mode").onchange = () => setMode(select("mode").value);
  select("quality").onchange = () => {
    const quality = select("quality").value;
    radius = quality === "low" ? 0.5 : quality === "high" ? 2 : 1;
    stream.vegetation = quality !== "low";
    stream.shadowCasters = quality !== "low";
    lighting.setQuality(quality);
    stream.detailRadius =
      quality === "low" ? 900 : quality === "high" ? 3000 : 1800;
    renderer.setPixelRatio(
      Math.min(
        devicePixelRatio,
        quality === "low" ? 0.6 : quality === "high" ? 1.5 : 1,
      ),
    );
    void stream.update(
      anchor[0] + controls.target.x,
      anchor[1] - controls.target.z,
      radius,
    );
  };
  select("landmark").onchange = () => {
    const l = landmarks.find((l) => l.id === select("landmark").value);
    if (l) void go(l.xy[0], l.xy[1], 350);
  };
  select("sector").onchange = () => {
    const s = manifest.sectors.find((s) => s.id === select("sector").value)!;
    void go(s.origin[0] + 1000, s.origin[1] - 1000);
  };
  // Coordinates come from pinned OSM place nodes or named source-road midpoints.
  function visitArea(id: string) {
    const area = focus.areas.find((a) => a.id === id);
    if (!area) return;
    select("neighbourhood").value = id;
    void go(area.xy[0], area.xy[1], 700);
  }
  select("neighbourhood").onchange = () =>
    visitArea(select("neighbourhood").value);
  document
    .querySelectorAll<HTMLButtonElement>("[data-area]")
    .forEach(
      (button) => (button.onclick = () => visitArea(button.dataset.area!)),
    );
  for (const key of ["roads", "footprints", "bounds"] as const)
    (el(key) as HTMLInputElement).onchange = () => {
      stream.debug[key] = (el(key) as HTMLInputElement).checked;
      stream.apply();
    };
  let inferredRequest = 0;
  const inferredToggle = el("inferred") as HTMLInputElement;
  inferredToggle.onchange = async () => {
    const request = ++inferredRequest;
    const enabled = inferredToggle.checked;
    el("inferred-note").hidden = !enabled;
    try {
      let preview: InferredManifest | null = null;
      if (enabled) {
        const response = await fetch("/world/inferred/south-01/manifest.json");
        if (!response.ok) throw Error(`HTTP ${response.status}`);
        preview = (await response.json()) as InferredManifest;
        if (preview.version !== 1 || !preview.sectors)
          throw Error("Unsupported inferred layer");
      }
      if (request !== inferredRequest) return;
      stream.setInferred(preview);
      await stream.update(
        anchor[0] + controls.target.x,
        anchor[1] - controls.target.z,
        radius,
        only,
      );
    } catch (error) {
      if (request !== inferredRequest) return;
      inferredToggle.checked = false;
      el("inferred-note").hidden = true;
      el("loading").textContent =
        `Inferred preview unavailable: ${String(error)}`;
    }
  };
  el("toggle").onclick = () => el("panel").classList.toggle("open");
  window.addEventListener("keydown", (e) => {
    if (
      e.target instanceof HTMLSelectElement ||
      e.target instanceof HTMLInputElement
    )
      return;
    if (
      ["KeyW", "KeyA", "KeyS", "KeyD", "KeyQ", "KeyE", "ShiftLeft"].includes(
        e.code,
      )
    ) {
      keys.add(e.code);
      e.preventDefault();
    }
  });
  window.addEventListener("keyup", (e) => keys.delete(e.code));
  window.addEventListener("blur", () => keys.clear());
  document.addEventListener("visibilitychange", () => {
    paused = document.hidden;
    keys.clear();
    last = 0;
  });
  function resize() {
    const w = innerWidth,
      h = innerHeight;
    perspective.aspect = w / h;
    perspective.updateProjectionMatrix();
    if (!validation) {
      ortho.left = (-1500 * w) / h;
      ortho.right = (1500 * w) / h;
      ortho.top = 1500;
      ortho.bottom = -1500;
      ortho.updateProjectionMatrix();
    }
    renderer.setSize(w, h);
  }
  window.addEventListener("resize", resize);
  const forward = new T.Vector3(),
    right = new T.Vector3(),
    delta = new T.Vector3();
  function loop(now: number) {
    requestAnimationFrame(loop);
    const elapsed = last ? now - last : 0;
    const dt = Math.min(elapsed / 1000, 0.05);
    last = now;
    if (paused) return;
    frames++;
    if (elapsed) frameTimes.push(elapsed);
    if (frameTimes.length > 300) frameTimes.shift();
    if (keys.size && !validation) {
      camera.getWorldDirection(forward);
      if (mode !== "fly") forward.y = 0;
      forward.normalize();
      right.crossVectors(forward, camera.up).normalize();
      const step = dt * (keys.has("ShiftLeft") ? 1600 : 350);
      delta
        .copy(forward)
        .multiplyScalar(
          (Number(keys.has("KeyW")) - Number(keys.has("KeyS"))) * step,
        )
        .addScaledVector(
          right,
          (Number(keys.has("KeyD")) - Number(keys.has("KeyA"))) * step,
        );
      if (mode === "fly")
        delta.y += (Number(keys.has("KeyE")) - Number(keys.has("KeyQ"))) * step;
      camera.position.add(delta);
      controls.target.add(delta);
    }
    controls.update();
    if (!validation) {
      const rebased = rebaseOrigin(anchor, camera.position, controls.target);
      if (rebased) {
        anchor = rebased.anchor;
        stream.anchor = anchor;
        stream.apply();
        originRebases++;
        lastRebaseDriftM = rebased.drift;
      }
    }
    if (now - lastStream > 600 && !validation) {
      lastStream = now;
      void stream.update(
        anchor[0] + controls.target.x,
        anchor[1] - controls.target.z,
        radius,
        only,
      );
    }
    lighting.prepare(
      controls.target,
      anchor,
      camera.position.distanceTo(controls.target),
      stream.revision,
      validation,
    );
    renderer.info.reset();
    renderer.render(scene, camera);
    if (now - lastStats > 400) {
      lastStats = now;
      const [lon, lat] = unproject(
        anchor[0] + controls.target.x,
        anchor[1] - controls.target.z,
      );
      el("coordinates").textContent =
        `${lat.toFixed(5)}° N  ${lon.toFixed(5)}° E`;
      const avg =
        frameTimes.reduce((a, b) => a + b, 0) / (frameTimes.length || 1);
      el("perf").textContent =
        `${(1000 / avg || 0).toFixed(0)} FPS · ${renderer.info.render.calls} draws · ${(renderer.info.render.triangles / 1000).toFixed(0)}k triangles`;
      el("loading").textContent = stream.errors.length
        ? stream.errors.at(-1)!
        : stream.inferredWarnings.length
          ? stream.inferredWarnings.at(-1)!
          : `${stream.loaded.size} sectors resident · ${stream.pending.size} loading`;
    }
  }
  await stream.update(anchor[0], anchor[1], radius);
  requestAnimationFrame(loop);
  Object.assign(window, {
    atlas: {
      manifest,
      async focusSector(id: string, flat = true) {
        const s = manifest.sectors.find((s) => s.id === id);
        if (!s) throw Error("Unknown sector");
        validation = flat;
        renderer.setPixelRatio(1);
        stream.debug = { roads: false, footprints: false, bounds: false };
        stream.clear();
        stream.validation = flat;
        only = id;
        anchor = [s.origin[0] + 1000, s.origin[1] - 1000];
        stream.anchor = anchor;
        camera = ortho;
        replaceControls();
        controls.enabled = false;
        camera.position.set(0, 6000, 0.001);
        controls.target.set(0, 0, 0);
        ortho.left = -1000;
        ortho.right = 1000;
        ortho.top = 1000;
        ortho.bottom = -1000;
        ortho.zoom = 1;
        ortho.updateProjectionMatrix();
        await stream.update(anchor[0], anchor[1], 0, id);
        stream.apply();
        camera.lookAt(0, 0, 0);
        lighting.prepare(
          controls.target,
          anchor,
          camera.position.distanceTo(controls.target),
          stream.revision,
          validation,
        );
        renderer.info.reset();
        renderer.render(scene, camera);
      },
      // Matched, north-up source inspection; no synthetic geometry or route changes.
      async focusBounds(bounds: [number, number, number, number]) {
        const [x0, y0, x1, y1] = bounds;
        const span = x1 - x0;
        if (
          bounds.length !== 4 ||
          !bounds.every(Number.isFinite) ||
          span < 50 ||
          span > 4000 ||
          Math.abs(span - (y1 - y0)) > 0.001
        )
          throw Error(
            "Inspection bounds must be a 50–4000 m square in EPSG:32644",
          );
        validation = true;
        renderer.setPixelRatio(1);
        stream.debug = { roads: false, footprints: false, bounds: false };
        stream.clear();
        stream.validation = true;
        only = undefined;
        anchor = [(x0 + x1) / 2, (y0 + y1) / 2];
        stream.anchor = anchor;
        camera = ortho;
        replaceControls();
        controls.enabled = false;
        camera.up.set(0, 0, -1);
        camera.position.set(0, 6000, 0);
        controls.target.set(0, 0, 0);
        ortho.left = -span / 2;
        ortho.right = span / 2;
        ortho.top = span / 2;
        ortho.bottom = -span / 2;
        ortho.zoom = 1;
        ortho.updateProjectionMatrix();
        await stream.update(anchor[0], anchor[1], span / 4000 + 0.001);
        stream.apply();
        camera.lookAt(0, 0, 0);
        lighting.prepare(controls.target, anchor, 6000, stream.revision, true);
        renderer.info.reset();
        renderer.render(scene, camera);
        return {
          bounds: [...bounds],
          crs: "EPSG:32644",
          northUp: true,
          pixels: [renderer.domElement.width, renderer.domElement.height],
          sectors: [...stream.loaded.keys()],
          mode: "flat geographic validation, not physical height/clearance proof",
        };
      },
      async visit(lon: number, lat: number) {
        validation = false;
        stream.validation = false;
        stream.clear();
        camera = perspective;
        replaceControls();
        const [x, y] = project(lon, lat);
        await go(x, y);
      },
      stats() {
        const sorted = [...frameTimes].sort((a, b) => a - b);
        return {
          frames,
          geometryIndexing: stream.indexGeometry
            ? "exact Float32 reuse"
            : "expanded triangles",
          lighting: lighting.stats(),
          paused,
          heldKeys: [...keys],
          cameraPosition: camera.position.toArray(),
          originUTM: [...anchor],
          originRebases,
          lastRebaseDriftM,
          sectorIds: [...stream.loaded.keys()],
          viewCoordinate: unproject(
            anchor[0] + controls.target.x,
            anchor[1] - controls.target.z,
          ),
          frameTimeMean:
            frameTimes.reduce((a, b) => a + b, 0) / (frameTimes.length || 1),
          frameTimeP95: sorted[Math.floor(sorted.length * 0.95)],
          drawCalls: renderer.info.render.calls,
          triangles: renderer.info.render.triangles,
          geometries: renderer.info.memory.geometries,
          textures: renderer.info.memory.textures,
          resident: stream.loaded.size,
          maxResident: stream.maxLoaded,
          cache: stream.cache.size,
          pending: stream.pending.size,
          downloadedBytes: stream.downloaded,
          inferred: {
            enabled: !!stream.inferredManifest,
            visibleFragments: [...stream.loaded.values()].reduce(
              (sum, g) =>
                sum +
                (g.getObjectByName("inferred-footprints")?.userData.fragments ??
                  0),
              0,
            ),
            cache: stream.inferredCache.size,
            downloadedBytes: stream.inferredDownloaded,
            warnings: [...stream.inferredWarnings],
          },
          loadTimes: stream.loadTimes,
          heapBytes:
            (
              performance as Performance & {
                memory?: { usedJSHeapSize: number };
              }
            ).memory?.usedJSHeapSize ?? null,
          errors: stream.errors,
          projection: manifest.projection_controls.map((c) => ({
            source: c.xy,
            browser: project(c.lon, c.lat),
          })),
        };
      },
      screenshot() {
        return renderer.domElement.toDataURL("image/png");
      },
    },
  });
  const params = new URLSearchParams(location.search);
  if (params.has("sector"))
    await (window as any).atlas.focusSector(params.get("sector"), true);
}
boot().catch((error) => {
  el("loading").textContent = String(error);
  console.error(error);
});
