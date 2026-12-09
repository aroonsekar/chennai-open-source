# Validation and known limitations

## Tested handoff

The clean distribution is assembled from accepted gameplay/roads checkpoint `8e13659`, with handoff documentation, licences and export tools. Gameplay model/controller/source road geometry are unchanged by this preparation.

- Independent staging checkout: npm clean install, **57 tests pass**, TypeScript check and Vite production build pass.
- Dataset integrity: **802 SHA-256 file records**, all **246 retained sectors** present. The checksum manifest is generated from the paired runtime pack.
- Road and walking production browser regressions are run against the isolated staged build, not the full private research checkout. Final status and captured reports are in `docs/release/AUDIT.md` / `docs/release/evidence/`.
- Existing Three.js chunk-size advisory remains; no dependency upgrade or performance improvement is claimed by this handoff.

Previous road checkpoint evidence: full-sector paint/wear support audit found zero unsupported/non-finite emitted vertices and zero signal poles on accepted road triangles. Its browser run completed about 102 m of actual keyboard-driven letter pickup/delivery and checked persistence, jump, touch, focus recovery and collision. These are functional checks, not a survey-grade accuracy score.

## Limits that matter to adopters

- 246 retained cells / ~791 km² denotes available geographic data, not complete detailed architecture. The active central focus is 16 areas / ~93.5 km². Sparse building data remains visibly sparse.
- OSM-derived roads/footprints are retained; heights, most widths, grade profiles and road details are often inferred. Landmark models are simplified studies.
- Signals are static; potholes are illustrated decals. No traffic simulation or damage model.
- The original character/controller is inspired by Messenger, not a claim of identical private physics, animation, backend or LOD constants.
- Browser screenshots/performance use Cloud Chromium/SwiftShader software WebGL. Physical phone/GPU coverage remains unverified.
- Historical comparison galleries and reference photos are omitted from the clean package; archive-notice pages replace their explorer links. Live world/road/character inspection is available.
- Optional GIS source data retains provenance but does not include every historic candidate/intermediate or the raw regional PBF. Exact regeneration requires the pinned inputs and appropriate research workflow.
- Automated credential scans are bounded checks, not proof that every privacy, security or rights issue has been discovered.
