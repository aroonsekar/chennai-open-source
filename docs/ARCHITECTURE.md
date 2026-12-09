# Architecture

Vite + TypeScript + Three.js. The app has separate HTML entry points and no server-side application.

## Geographic world

EPSG:4326 source data is projected to EPSG:32644. One game unit is one metre. A sector stores local `[x,z]` positions and a projected origin. Global easting is `origin[0] + x`; northing is `origin[1] - z`. Height is separate Y. Runtime origin rebasing keeps GPU coordinates small.

`public/world/manifest.json` indexes 246 retained 2 km cells and raw/compressed payloads. Sector JSON contains road triangles, building footprints, surface/water layers, source lines and metadata. `Streamer` selects nearby cells, caches a bounded working set, rebuilds nearby LOD and disposes unloaded GPU geometry.

`src/world/rendering/sector.ts` builds batched surfaces/buildings; `src/world/landmarks/` adds original simplified studies at mapped locations. `*-data.ts` landmark arrays and `src/world/geo/focus.json` include geographic data and follow data licensing, not a blanket MIT grant.

## Roads

Metadata sidecars in `public/world/road-details/` associate source line indices with width provenance, global dash phase, junctions and mapped crossing/signal nodes. `layout.ts` generates deterministic near detail, sampling accepted road triangles. `materials.ts` uses original procedural shaders; `render.ts` batches paint/wear/dividers and instances signals. Pole/median colliders synchronize with visible LOD. Source road topology stays unchanged.

## Playable character

`src/walking/controller.ts` integrates movement with bounded fixed-step catch-up. `input.ts` handles keyboard and concurrent touch pointers. `character.ts`/`motion.ts` implement the original articulated model and gait. `ground.ts` queries mapped terrain, buildings, water and road props. `main.ts` assembles streaming, camera, delivery state and HUD.

The earlier auto mode reuses road/network data through `src/driving/`. The original fictional prototype is separate. `src/character-review/` and `/character.html` provide character comparison/scale tooling; these do not contain third-party source assets.

## Data lifecycle

The clean release separates code, runtime dataset and optional master GIS data. It retains the known working snapshot. Historical scripts under `scripts/geo/` include experiments and guarded integrations tied to old baselines; inspect each script before applying it to a new world. Do not blindly rerun a historical bootstrap over accepted data.
