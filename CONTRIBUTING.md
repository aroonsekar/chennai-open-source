# Contributing

Start with the README and run `npm ci`, `npm run data:verify`, `npm test` and `npm run build`. Use a feature branch and a focused pull request. Describe the problem, resulting behaviour, affected routes and evidence. Small docs-only changes do not require new tests.

## Preserve geography

Do not move roads or landmarks for composition. Keep source IDs, tags, projected coordinates and sector boundaries. Mark inferred heights, widths, decorations and detected footprints explicitly. For data changes, record source URL, snapshot, licence, acquisition bounds, CRS and regeneration steps. Do not add proprietary tiles, imagery, model dumps or protected assets.

## Code boundaries

World geometry and streaming live in `src/world/`; walking input/controller/character in `src/walking/`; previous driving gameplay in `src/driving/`. Reuse geometry/materials, bound timestep catch-up, dispose GPU resources on unload and clear controls after cancellation/blur. Avoid per-frame allocation in hot paths.

## Validation

Run tests appropriate to the change. Visual or movement changes need actual browser inspection and screenshots with a stated viewport, route and graphics backend. Separate test teleports/pose previews from actual input-driven traversal. For geographic changes, measure source/render geometry and seams; a pretty screenshot is not proof of alignment. Record physical-GPU testing separately from SwiftShader.

## Licences

Contributions of original code are made under MIT. Geographic data and third-party material retain their own applicable licences; include provenance and attribution. The project's root licence is not permission to relicense external data. Please contribute only material you have authority to share.

## Reports and communication

Use the issue templates for reproducible bugs or dataset problems. Do not post credentials or private recordings in public issues. For a suspected secret in the repository, contact the maintainer privately using their GitHub profile; do not reproduce the secret in a public report. No support response time is promised.
