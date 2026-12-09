import { test } from "node:test";
import assert from "node:assert/strict";
import * as T from "three";
import { Streamer } from "../src/world/streaming/streamer";
import type { Manifest, SectorData } from "../src/world/types";
const info = {
  id: "test",
  origin: [0, 2000],
  bounds: [0, 0, 2000, 2000],
  bbox: [0, 0, 1, 1],
  bytes: 1,
  buildings: 0,
  status: "fixture",
  area_km2: 4,
};
const manifest: Manifest = {
  sectors: [info],
  landmarks: [],
  default: [0, 0],
  master_status: "fixture",
  projection_controls: [],
};
const data: SectorData = {
  id: "test",
  origin: info.origin,
  bounds: info.bounds,
  surfaces: [],
  lines: [],
  trees: [],
  buildings: [],
};
const preview = {
  version: 1,
  sectors: { test: { bytes: 1, fragments: 1, sha256: "fixture" } },
  unique_candidates: 1,
};
const payload = {
  id: "test",
  origin: info.origin,
  buildings: [
    {
      id: "ml",
      rings: [
        [
          [10, 10],
          [20, 10],
          [20, 20],
          [10, 20],
          [10, 10],
        ],
      ],
      height: 6,
      height_source: "illustrative",
      confidence: 0.9,
      sources: [],
    },
  ],
};
function fixture() {
  const scene = new T.Scene(),
    s = new Streamer(scene, manifest);
  s.cache.set("test", data);
  s.inferredManifest = preview;
  s.wanted.add("test");
  return s;
}
test("source validation suppresses optional geometry and its network requests", async () => {
  const before = globalThis.fetch;
  let calls = 0;
  globalThis.fetch = async () => {
    calls++;
    throw Error("unexpected fetch");
  };
  const s = fixture();
  s.validation = true;
  try {
    await s.load(info);
    assert.equal(calls, 0);
    assert.equal(s.loaded.size, 1);
    assert.equal(
      s.loaded.get("test")!.getObjectByName("inferred-footprints"),
      undefined,
    );
    assert.deepEqual(s.errors, []);
  } finally {
    s.clear();
    globalThis.fetch = before;
  }
});
test("disabling the optional layer disposes batched geometry and clears decoded cache", async () => {
  const before = globalThis.fetch;
  globalThis.fetch = async () => new Response(JSON.stringify(payload));
  const s = fixture();
  try {
    await s.load(info);
    const mesh = s.loaded
      .get("test")!
      .getObjectByName("inferred-footprints") as T.Mesh;
    assert.ok(mesh);
    assert.equal(s.inferredCache.size, 1);
    let disposed = false;
    mesh.geometry.addEventListener("dispose", () => (disposed = true));
    s.setInferred(null);
    assert.ok(disposed);
    assert.equal(s.inferredCache.size, 0);
    assert.equal(s.scene.children.length, 0);
  } finally {
    s.clear();
    globalThis.fetch = before;
  }
});
test("invalid optional origin retains the accepted sector and exposes a warning", async () => {
  const before = globalThis.fetch;
  globalThis.fetch = async () =>
    new Response(JSON.stringify({ ...payload, origin: [999, 999] }));
  const s = fixture();
  try {
    await s.load(info);
    assert.equal(s.loaded.size, 1);
    assert.equal(s.inferredWarnings.length, 1);
    assert.deepEqual(s.errors, []);
    assert.equal(
      s.loaded.get("test")!.getObjectByName("inferred-footprints"),
      undefined,
    );
  } finally {
    s.clear();
    globalThis.fetch = before;
  }
});
test("late optional response cannot reattach an inferred mesh after opt-out", async () => {
  const before = globalThis.fetch;
  let finish!: (r: Response) => void;
  globalThis.fetch = () => new Promise((resolve) => (finish = resolve));
  const s = fixture();
  try {
    const pending = s.load(info);
    s.setInferred(null);
    s.wanted.add("test");
    await s.load(info);
    finish(new Response(JSON.stringify(payload)));
    await pending;
    assert.equal(s.loaded.size, 1);
    assert.equal(s.scene.children.length, 1);
    assert.equal(s.inferredCache.size, 0);
    assert.equal(
      s.loaded.get("test")!.getObjectByName("inferred-footprints"),
      undefined,
    );
    assert.deepEqual(s.errors, []);
  } finally {
    s.clear();
    globalThis.fetch = before;
  }
});
