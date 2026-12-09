import * as T from "three";
import type { Manifest, SectorData, SectorInfo } from "../types";
import { distanceToBounds } from "../geo/lod";
import { buildSector, disposeSector } from "../rendering/sector";
import {
  buildInferredSector,
  type InferredSector,
  type InferredManifest,
} from "../inferred/geometry";
export class Streamer {
  inferredManifest: InferredManifest | null = null;
  inferredCache = new Map<string, InferredSector>();
  inferredWarnings: string[] = [];
  inferredDownloaded = 0;
  setInferred(manifest: InferredManifest | null) {
    this.clear();
    this.inferredManifest = manifest;
    this.inferredWarnings = [];
    if (!manifest) this.inferredCache.clear();
  }
  loaded = new Map<string, T.Group>();
  cache = new Map<string, SectorData>();
  pending = new Map<string, AbortController>();
  wanted = new Set<string>();
  errors: string[] = [];
  roadDetailWarnings: string[] = [];
  loadTimes: number[] = [];
  downloaded = 0;
  maxLoaded = 0;
  validation = false;
  debug = { roads: false, footprints: false, bounds: false };
  vegetation = true;
  shadowCasters = false;
  revision = 0;
  detailRadius = 900;
  detailCellSize = 400;
  indexGeometry = true;
  anchor = [0, 0];
  center = [0, 0];
  constructor(
    public scene: T.Scene,
    public manifest: Manifest,
  ) {}
  async update(x: number, y: number, radius: number, only?: string) {
    this.center = [x, y];
    const nearby = this.manifest.sectors.filter((s) =>
      only
        ? s.id === only
        : Math.abs(s.origin[0] + 1000 - x) < (radius + 0.5) * 2000 &&
          Math.abs(s.origin[1] - 1000 - y) < (radius + 0.5) * 2000,
    );
    this.wanted = new Set(nearby.map((s) => s.id));
    for (const [id, c] of this.pending)
      if (!this.wanted.has(id)) {
        c.abort();
        this.pending.delete(id);
      }
    for (const [id, g] of this.loaded)
      if (!this.wanted.has(id)) {
        disposeSector(g);
        this.loaded.delete(id);
        this.revision++;
      }
    for (const s of nearby) {
      const root = this.loaded.get(s.id);
      if (
        root &&
        (root.userData.roofOnly !== this.roofOnly(s) ||
          root.userData.detailKey !== this.detailKey())
      ) {
        disposeSector(root);
        this.loaded.delete(s.id);
        this.revision++;
      }
    }
    await Promise.all(nearby.map((s) => this.load(s)));
    this.apply();
    this.maxLoaded = Math.max(this.maxLoaded, this.loaded.size);
  }
  detailKey() {
    // Explorer defaults to 400 m; walking uses smaller cells to keep nearby walls present.
    return this.validation
      ? "flat"
      : `${Math.floor(this.center[0] / this.detailCellSize)}:${Math.floor(this.center[1] / this.detailCellSize)}:${this.detailRadius}:${this.shadowCasters}`;
  }
  roofOnly(s: SectorInfo) {
    return (
      !this.validation &&
      distanceToBounds(this.center[0], this.center[1], s.bounds) >
        this.detailRadius
    );
  }
  async load(s: SectorInfo) {
    if (this.loaded.has(s.id) || this.pending.has(s.id)) return;
    const controller = new AbortController();
    this.pending.set(s.id, controller);
    const t = performance.now();
    try {
      let data = this.cache.get(s.id);
      if (!data) {
        const compressed =
          !!s.compressedBytes && typeof DecompressionStream !== "undefined";
        const r = await fetch(`/world/${s.id}.json${compressed ? ".gz" : ""}`, {
          signal: controller.signal,
        });
        if (!r.ok) throw Error(`${s.id}: HTTP ${r.status}`);
        if (compressed) {
          const bytes = await r.arrayBuffer();
          const signature = new Uint8Array(
            bytes,
            0,
            Math.min(2, bytes.byteLength),
          );
          // Some static servers set Content-Encoding and the browser decompresses first.
          data =
            signature[0] === 31 && signature[1] === 139
              ? ((await new Response(
                  new Blob([bytes])
                    .stream()
                    .pipeThrough(new DecompressionStream("gzip")),
                ).json()) as SectorData)
              : (JSON.parse(new TextDecoder().decode(bytes)) as SectorData);
        } else data = (await r.json()) as SectorData;
        this.downloaded += compressed ? s.compressedBytes! : s.bytes;
        this.cache.set(s.id, data);
        while (this.cache.size > 16)
          this.cache.delete(this.cache.keys().next().value!);
      }
      if (
        !this.validation &&
        !data.roadCatalogue &&
        data.lines.some((line) => line.kind === "roads")
      ) {
        try {
          const detailResponse = await fetch(
            `/world/road-details/${s.id}.json`,
            { signal: controller.signal },
          );
          if (!detailResponse.ok) throw Error(`HTTP ${detailResponse.status}`);
          const catalogue = await detailResponse.json();
          if (catalogue.id !== s.id || catalogue.version !== 1)
            throw Error("Road catalogue mismatch");
          data.roadCatalogue = catalogue;
        } catch (e) {
          if (!controller.signal.aborted)
            this.roadDetailWarnings.push(`${s.id}: ${String(e)}`);
        }
      }
      let inferred: InferredSector | undefined;
      if (!this.validation && this.inferredManifest?.sectors[s.id]) {
        try {
          inferred = this.inferredCache.get(s.id);
          if (!inferred) {
            const response = await fetch(
              `/world/inferred/south-01/${s.id}.json`,
              { signal: controller.signal },
            );
            if (!response.ok) throw Error(`HTTP ${response.status}`);
            const candidate = (await response.json()) as InferredSector;
            if (
              candidate.id !== s.id ||
              candidate.origin[0] !== s.origin[0] ||
              candidate.origin[1] !== s.origin[1]
            )
              throw Error(
                "Inferred layer origin does not match the source sector",
              );
            if (!controller.signal.aborted && this.inferredManifest) {
              inferred = candidate;
              this.inferredDownloaded +=
                this.inferredManifest.sectors[s.id].bytes;
              this.inferredCache.set(s.id, candidate);
              while (this.inferredCache.size > 16)
                this.inferredCache.delete(
                  this.inferredCache.keys().next().value!,
                );
            }
          }
        } catch (e) {
          if (!controller.signal.aborted) {
            this.inferredWarnings.push(
              `${s.id}: inferred layer unavailable (${String(e)})`,
            );
            this.inferredWarnings = this.inferredWarnings.slice(-8);
          }
        }
      }
      if (
        controller.signal.aborted ||
        this.pending.get(s.id) !== controller ||
        !this.wanted.has(s.id)
      )
        return;
      const roofOnly = this.roofOnly(s);
      const root = buildSector(
        data,
        this.validation,
        roofOnly,
        {
          center: [this.center[0] - s.origin[0], s.origin[1] - this.center[1]],
          radius: this.detailRadius,
        },
        this.shadowCasters,
        this.indexGeometry,
      );
      if (inferred && !this.validation && this.inferredManifest) {
        const preview = buildInferredSector(inferred, roofOnly);
        if (preview) root.add(preview);
      }
      root.userData.roofOnly = roofOnly;
      root.userData.detailKey = this.detailKey();
      // Place each tile before exposing it; a slower neighbouring request
      // must not leave this geometry briefly attached at the render origin.
      root.position.set(
        s.origin[0] - this.anchor[0],
        0,
        this.anchor[1] - s.origin[1],
      );
      this.scene.add(root);
      this.loaded.set(s.id, root);
      this.revision++;
      this.loadTimes.push(performance.now() - t);
    } catch (e) {
      if (!controller.signal.aborted) this.errors.push(String(e));
    } finally {
      if (this.pending.get(s.id) === controller) this.pending.delete(s.id);
    }
  }
  apply() {
    for (const [id, g] of this.loaded) {
      const s = this.manifest.sectors.find((s) => s.id === id)!;
      g.position.set(
        s.origin[0] - this.anchor[0],
        0,
        this.anchor[1] - s.origin[1],
      );
      g.traverse((o) => {
        if (o.name === "road-debug") o.visible = this.debug.roads;
        if (o.name === "footprint-debug") o.visible = this.debug.footprints;
        if (o.name === "boundary-debug") o.visible = this.debug.bounds;
        if (o.name === "vegetation") o.visible = this.vegetation;
      });
    }
  }
  clear() {
    for (const c of this.pending.values()) c.abort();
    this.pending.clear();
    for (const g of this.loaded.values()) disposeSector(g);
    this.loaded.clear();
    this.revision++;
  }
}
