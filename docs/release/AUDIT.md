# Open-source handoff audit — 9 December 2026

**Historical pre-publication audit.** The owner subsequently authorised a new public repository on 9 December 2026. This audit records preparation and validation; release availability is established by the published GitHub release, not by this checklist.

## Completed preparation

- [x] Clear README with own-game screenshots, setup, exact routes, controls, build instructions, reusable modules, coverage and limitations.
- [x] Original implementation offered under MIT; geographic/data exceptions explicitly identified. Root package remains `private: true` to prevent accidental npm publication; that flag is unrelated to GitHub visibility.
- [x] ODbL-1.0 and CC BY 4.0 texts retained; OSM / Geofabrik / optional Overture / Google Open Buildings lineage documented separately. Embedded geographic TS arrays are not silently labelled MIT.
- [x] Actual runtime npm dependency versions/licences inventoried; full available licence texts copied. Builds include distribution notices under `/licenses/`.
- [x] No Messenger recording/crops/montages, third-party photographs, PDFs, raw PBF or old Git history in the clean export. Only two explicitly selected own-game PNGs are allowed into the source archive.
- [x] Source (~1 MB), playable dataset (~64 MB) and optional GIS master data (~62 MB) separated into archive assets; checksums and included/excluded inventories generated. Exact final sizes/digests are in `release-manifest.json` and `SHA256SUMS` beside the archives.
- [x] Contribution guidance, issue/PR templates and accurately labelled type-check CI prepared.
- [x] Clean staged distribution installed and built independently; **57 tests pass**, **802 SHA-256 dataset records / 246 sectors verified**. Missing-data and modified-data negative checks pass. The final clean-clone road audit and character-metrics commands also pass without pre-existing report directories; dataset hashes still match after the audit/build.
- [x] Production Chromium/SwiftShader road browser suite passes, including close-up/intersection views, mobile resize, orbit/touch cancellation and reload; no captured runtime errors. Walking suite completes **101.6 m** using actual inputs, one ₹45 delivery, duplicate-reward prevention, save reload, jump, concurrent touch/run/jump, blur/visibility recovery and previous auto route smoke. No movement-state teleport was used for traversal.
- [x] Every documented 3D route and representative archive/licence pages pass a production smoke check. An implicit missing favicon on the character study page was fixed. Metrics/audit tools now create their report directories, so a new source-only Git history does not depend on ignored placeholder files.
- [x] Export screenshots visually inspected. Browser result records are under `evidence/`; original reference media is not used in this evidence package.

## History and privacy review

Gitleaks **v8.30.1**, downloaded from its official release and verified against the release checksum, scanned **all 52 fetched commits / all fetched refs**, approximately **1.36 GB** of commit content. Result: **no credential matches**. A second redacted directory scan of the isolated export/build also reported no matches. These are scanner results, not a guarantee that every secret or privacy concern is absent. Logs and tool provenance are retained in `evidence/`.

All observed Git author email values use the GitHub `users.noreply.github.com` form. Git history contains architectural reference photos and Messenger comparison imagery: this is a redistribution/history concern even though the credential scan passed. The original private repository and branches are preserved. The safe proposed release route is a **new repository from the clean source archive**, with a new history. Do not expose all old refs by toggling the research repository public.

The optional master GIS pack contains licensed public map records and source metadata, which may include public OSM contributor/source tags. These are public-source map records; the exporter does not anonymise them. Original game recordings and Drive backup URLs are not part of the clean package.

## Remaining owner/publication steps

- [x] MIT grant and separate data notices prepared; owner requested open-source publication.
- [x] Owner authorised a new public repository; publish only the clean source tree with new Git history.
- [ ] Upload matching runtime/GIS assets and checksums, then replace the README's provisional asset instructions with the actual public release links.
- [ ] Test a fresh public clone/download against those final links. Type-only CI is not a substitute for dataset/browser release checks.
- [ ] Owner sends the LinkedIn message/demo or grants private access, as preferred. No third-party contact has been made.

Physical phone/GPU performance, exact architectural fidelity and a fully automatic reconstruction from today's changing OSM snapshot remain outside this handoff's verified scope. Historical GIS experiments can require inputs omitted from the clean release; see `docs/DATASETS.md`.
