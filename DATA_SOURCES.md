# Geographic sources and licensing

Primary geometry: OpenStreetMap contributors, acquired through Geofabrik southern India PBF. Data license: Open Database License 1.0, https://opendatacommons.org/licenses/odbl/1-0/ . Attribution: © OpenStreetMap contributors, https://www.openstreetmap.org/copyright . Derived geographic databases retain ODbL attribution and share-alike terms; application code is separate.

Source: https://download.geofabrik.de/asia/india/southern-zone-latest.osm.pbf . The raw regional file is excluded from Git due to size; acquisition script, source date, checksum and derived extracts make processing reproducible. It is retained in the Cloud workspace.

References will be rendered directly from OSM geometry with consistent EPSG:32644 bounds and north-up orientation. No proprietary map screenshots or textures are used. Licensed Central, Santhome and lighthouse photographs are retained under `data/chennai/references/photos/` with individual author/source/license records. These oblique photos inform architectural studies; they are not georeferenced comparison images. DGLL supplies published lighthouse dimensions. Footprint geometry alone does not certify architectural recognition.

OSM is authoritative for this pipeline's source fidelity, not a guarantee of survey accuracy or complete real-world coverage. Missing footprints remain empty. Inferred heights and road widths are explicitly marked. No invented filler road or building geometry is permitted.

Acquisition probes: Overpass main endpoint returned HTTP 406. Alternative public endpoint requested an identifying User-Agent; an identified retry was attempted. A small OSM map API probe succeeded, but bulk acquisition uses Geofabrik to avoid burdening the editing API.

A small read-only OSM API reference around Chennai Central was acquired on 2026-11-16 at bbox `[80.274,13.0815,80.278,13.084]` (EPSG:4326), retained as `references/metadata/central-current.osm`. URL: https://api.openstreetmap.org/api/0.6/map?bbox=80.274,13.0815,80.278,13.084 . It is a separate current-reference check, not silently mixed into the checksum-verified regional geometry snapshot. Attribution/license remain OSM/ODbL.

The full coastal driveable-road extract retains 196,014 ways in six latitude chunks under `master/coastal-roads/`. It uses the same checksum-verified PBF snapshot, with a 5 km routing halo around the master study envelope. Current route measurements prefer source names/refs and preserve every traversed way ID; rejected major-road-only candidates remain in validation history.

Central footprint investigation also queried Overture Maps buildings release `2026-10-21.0` for the same small reference bbox. The 112-feature GeoJSON retains per-record lineage (66 OSM, 33 Google Open Buildings, 13 Microsoft ML Buildings). Attribution: © OpenStreetMap contributors, Overture Maps Foundation; Microsoft Global ML Building Footprints; Google Open Buildings. The Overture buildings theme is ODbL; Google source data is CC BY 4.0. See https://docs.overturemaps.org/attribution/ and `central-overture-reference.json`. This dataset is reference-only. Reused OSM geometry is not independent verification, and ML detections are not promoted as verified station footprints.

Kapaleeshwarar east gateway study uses source footprint `w208567697`, the nearby current OSM main entrance `n4082388476` (0.642 m from the footprint, tagged physical width 3.8 m), and the 37 m gopuram height published by Incredible India. The small current-reference bbox is `[80.2692,13.0331,80.2705,13.0343]`; it does not replace the pinned regional snapshot. A CC BY-SA 3.0 eastern-facade photo by PlaneMad is retained unchanged with attribution. The gateway identity is evidence-supported, not independently surveyed. Tier dimensions, coloured ornaments and opening height are explicitly inferred. See `kapaleeshwarar-reference.json`.

Seven small current OSM map API windows were acquired for road-island review. XML, acquisition metadata, north-up reference images and projected scales are retained in `references/road-islands`. Six shared-node construction-road paths were independently recovered from the pinned regional PBF (21 requested ways found). One island remains unresolved. Construction tags are source evidence, not proof of present road closure; past opening-date tags are not treated as opening confirmation. No graph geometry was changed. Source-review images are available separately from 3D comparisons at `/world/road-review/`.

Chepauk's architectural study uses mapped stadium stand footprint `r60961` with its original open-field hole. Its 2023-03-22 Commons photograph and attribution are retained; vertical dimensions and stand segmentation are inferred. See `chepauk-reference.json` and `stadium-study.json`. Fort Museum's 2025 photograph is CC BY 4.0; a small current OSM reference retains `w1089790865`, but no mapped entrance on that outline independently establishes facade orientation. Photo camera GPS is not substituted for building coordinates.

## Derived road profiles and terrain openings

The public core retains original OSM geographic fields and adds separately identified visual meshes. Road elevations use source connectivity, bridge/tunnel ordering, 6% centreline grade limits and a 3 m diagnostic road-crossing separation. These are explicit model assumptions, not surveyed heights or navigation clearance. Preferred heights are 5/−4 m per layer; minimum tagged-span bounds are +1.5/−2.5 m per layer. Ordinary road segments intersecting mapped water have nonnegative datum support. Open approach cuts follow negative road surfaces while mapped tunnel roofs remain covered. No DEM, proprietary imagery or inferred new street is used.

The exact candidate manifest and reports are sealed in `data/chennai/validation/ribbon-promotion-candidate.json`; installation provenance is in `ribbon-promotion.json`. Original source fields are compared before installation. Two mapped tunnel endpoints have no extracted driveable approach; no connecting street was invented.

## Government Museum Theatre

The theatre study uses pinned OSM building w1126975451 and parent w1126975457. A separately acquired current OSM window agrees with the quantized pinned outlines within 0.552 mm and 0.666 mm respectively; acquisition/bounds/version metadata is saved in `references/metadata/museum-map-reference.json`. The parent duplicates the entire theatre footprint. Only visual ownership of that volume changes; neither original record is edited.

The public-domain October 2007 theatre photograph by L.vivian.richard is retained as an unmodified Wikimedia reference thumbnail with the complete image-info licensing record. It establishes observed facade features, not surveyed dimensions or present condition. The 11-bay, 8.8 m-high, 2.3 m-deep arcade is explicitly inferred. Generated source geometry remains attributed to OpenStreetMap contributors under ODbL.


Senate House study: source OSM building w23894473 in sector utm44-211-722. Current-reference bbox `[80.2825,13.0644,80.2834,13.0658]` (WGS84) acquired 2026-11-16; original API XML and metadata retained. The OSM rectangle is coarse, not a verified detailed architectural plan. The [SB Construction conservation brochure](https://sbconstruction.org/wp-content/uploads/2020/12/senate-house-renovation.pdf), page 6, supplied visual reference for red masonry, domed towers and arched/circular openings. It was inspected temporarily; its photographs/PDF are not redistributed or used as textures. Its hash and limitations are recorded in `references/metadata/senate-reference.json`. The [Government Museum 2005 directory](https://govtmuseumchennai.org/uploads/topics/16529639911706.pdf), PDF page 169, supports historical identification only. Commons image metadata was retained in `senate-photos.json`; image download attempts returned HTTP 403, so no Commons Senate photographs are claimed as acquired. Heights, tower positions, hall subdivisions and ornamental details are inference.

Central frontage way w214739119 history was acquired from the public OSM API on 2026-11-16. The six versions and source URL are retained as `central-frontage-history.osm` / `.json` under reference metadata. Its 2019 retagging as a roof does not establish an independent historic-station facade footprint. No source geometry was replaced.


Road topology review (2026-11-16): small OSM API map windows, global `node/{id}/ways` parent lists, selected way/node histories and changeset metadata are retained in `references/topology-review/`. Every XML response has a source URL, acquisition timestamp, checksum, review bbox, sector and CRS/scale sidecar. The sources are OSM/ODbL; references to Bing/Esri in original edit metadata describe the historical mapper's declared sources, not imagery acquired or redistributed by this project. The island's pre-edit geometry uses historical node versions strictly before 2024-05-21T11:02:52Z. Original node identities establish the lost shared-node connection; present physical access is not inferred from that history. Source maps use consistent 140 m north-up bounds and are separate from reconstructed-world comparisons.

## Southern band south-01 source acquisition

`data/chennai/expansion/south-01/source/acquisition.json` records a checksum-verified pass over the same Geofabrik 2026-11-14T21:20:41Z regional PBF. Acquisition bounds are [80.18, 12.84, 80.32, 12.90], EPSG:4326; complete intersecting features and source node IDs are retained. Ten layer files total 4,768,900 bytes. Their individual SHA-256 hashes, source URL, acquisition timestamp, ODbL attribution and extraction errors/geometry validity results are recorded. Original PBF SHA-256 is unchanged.

The audit retains 45 per-cell reference metadata files with UTM bounds, orientation, 2,000 m / 768 px scale, snapshot and source digest. The overview has a separate uniform 15.8302576 m/px scale and explicit bounds in metrics.json. These are independent source rasterisations, not 3D renders, protected imagery or administrative-neighbourhood claims. Sparse mapped footprints are not filled with invented buildings.

## Southern candidate source merge and comparisons

`audit/source-merge.json` records the OSM-ID merge and per-layer SHA-256 hashes. Shared geometries and node sequences must match exactly; original core records retain their provenance annotations. The separately projected core/band polygons are unioned without simplifying away the latitude-12.90 boundary vertices. The saved candidate manifest and raw/gzip payloads have a separate checksum ledger.

Matched candidate maps retain source/render/overlay/difference images, EPSG:32644 bounds, source snapshot/SHA, acquisition timestamp and pixel scale. The default comparison is 2 km / 768 px. A flagged small coastal cell additionally has a matched 2 km / 3072 px comparison; these different-resolution pairs are reported separately and never directly overlaid with each other. The original 768px raster failure remains in its metrics. Its diagnosis uses actual Three.js road triangles against independent source road buffers and records the antialiased colors. Widths and vertical dimensions remain inferred where untagged.

## Inferred southern road profiles and retention provenance

`profiles/seal.json` binds solved-profile and accepted baseline hashes and the saved candidate raw/gzip payloads. `unanchored-*` reports preserve the earlier solver result that changed unrelated accepted heights. These are mathematical inferences over unchanged OSM topology, not newly acquired elevations. The 577 tagged bounds cover the merged source graph; 27 tagged ways occur in rendered candidate profile probes. There are no distinct-layer driveable-road crossings inside the candidate cells, while the existing 330 crossing constraints remain in the merged solve. Full deck/rail clearance and surveyed dimensions are not inferred from centreline checks.


## Integrated core + south-01 catalogue

`data/chennai/master/runtime-catalogue.json` is now the current combined source ledger:10 merged geographic layers, pinned2026-11-14T21:20:41Z OSM/Geofabrik snapshot, per-layer checksums and source provenance. The original `master/acquisition.json` remains the historical core acquisition record. `runtime-scope.json` records exact projected coverage and both acquisition envelopes. `road-profiles.json.gz` is a portable, source-hashed JSON archive of inferred continuous heights; it is not surveyed elevation. Existing source nodes and solved node heights round-trip exactly, with maximum interpolated-knot round-off1.63e-14m. ODbL attribution and source licensing continue to apply.

Historical pre-integration extraction/merge audits must be replayed in an isolated checkout at b4944c9; they are guarded against overwriting combined accepted sources. Previous117-cell payload/manifest evidence is preserved in `data/chennai/validation/runtime-history/core-117/`; original master layers remain available in that Git checkpoint.


## Southern footprint reference audit (no runtime additions)

Overture buildings release 2026-10-21.0 was queried over `[80.18,12.84,80.32,12.90]` on 2026-11-16. The 39,923-feature, 22,242,678-byte GeoJSON and per-feature lineage are retained under `data/chennai/references/south-01-buildings/`; SHA256 `056def88562342dcbda5a61a0663672be86391279306d14ddd90c3bf30ec8975`. It contains 6,398 OSM-reused records, 25,943 Google Open Buildings and 7,582 Microsoft ML Buildings records. Reused OSM is older source reuse, not independent evidence. Google/Microsoft detections are inferred footprints, not verified buildings. Attribution: © OpenStreetMap contributors; Overture Maps Foundation; Microsoft Global ML Building Footprints; Google Open Buildings. Buildings theme ODbL-1.0; Google source CC BY 4.0. Official attribution: https://docs.overturemaps.org/attribution/ .

Conservative screening retains 4,520 unverified candidates with confidence ≥ 0.85, valid geometry, 10–100,000 m² area and no > 0.5 m² overlap with mapped roads, OSM footprints, water/sea, mapped green spaces or another ML footprint. The candidate and review datasets are separate from accepted source/runtime files. Missing confidence is not assumed to pass. The 45 matched north-up map pairs are reference comparisons, not 3D validation or proof of physical completeness.


## Optional inferred-footprint preview

A separate `public/world/inferred/south-01/` dataset contains 4,247 Google Open Buildings-derived candidates from the retained Overture reference. The stronger pilot screen rejects any measurable mapped or ML footprint overlap (>1e-6 m²) and records two candidates with no area inside the exact projected acquisition polygon. 4,330 clipped fragments occupy 24 cells; 273 original screened candidates are excluded with reasons. Per-feature source lineage, confidence and illustrative height provenance remain in each cell payload. The six-metre preview height is a display choice, not an Overture/survey measurement.

This optional layer never modifies accepted OSM building payloads or geographic scores. Attribution is displayed on opt-in: Overture Maps Foundation, Google Open Buildings, CC BY 4.0 / ODbL-1.0. Independent visual verification has not been completed; the candidates must not be relabelled as verified footprints.


## Pinned-source southern road references

Six local reference windows were extracted from the same checksum-verified regional PBF (snapshot 2026-11-14T21:20:41Z), including all highway categories and tagged barrier/access nodes. All 53 reviewed component ways retain the source node IDs and coordinates. Records, versions, bounds, acquisition dates and hashes are under `data/chennai/references/runtime-road-graph/`. The first windows left three reachable networks beyond their bounds; a second extraction expands only those windows. Original references/maps/results are preserved under `data/chennai/validation/runtime-road-graph/iteration-1/`.

The matched plots use EPSG:32644 metres, north-up orientation and 768² pixels with per-case square bounds and scale. Runtime plots read actual sector JSON centrelines; they are not new WebGL renders. Road widths in these schematic plots are visual line weights. OSM/ODbL attribution applies. One-way, access=private/permissive, unpaved surfaces and barrier evidence are retained; a structural path is not public vehicle-access authorization. No master/runtime road geometry is modified by this audit.

## Boundary-halo-01 acquisition

Acquired 2026-11-16 from the same locally pinned Geofabrik southern-zone PBF (OSM snapshot 2026-11-14T21:20:41Z, SHA-256 `8bd3841bec0eb4f758c6110ea943a71dedfcc5e78cfcb8a58f4922e41f7e33b9`). Attribution © OpenStreetMap contributors; ODbL-1.0. No new regional download or proprietary imagery. Exact 10.358575 km² projected selection; padded WGS84 bounds are only a prefilter. Full all-layer scan: 385.787 seconds, 0 extraction errors/invalid source geometries.

`data/chennai/expansion/boundary-halo-01/source/acquisition.json` records per-layer checksums, selection, bounds, timestamp and provenance. Source includes 516 road ways, 496 footprints, 11 water polygons, 2 waterways, 2 coastline ways, 26 parks/green spaces, 12 named landmark points and 6 administrative boundaries; no mapped building parts or railway ways intersect this added selection. Shared source records are retained exactly; only the known historical extractor annotation `geometry_verified=source-fidelity only` differs from the new extraction and is preserved in the accepted records. These counts describe mapped source coverage, not physical completeness. Matched sector reference metadata is saved in the candidate comparison gallery.


## Installed boundary-halo-01 catalogue

The current catalogue combines the original core, south-01 and exact four-cell completion from the same pinned snapshot: 45,546 road ways and 218,187 source building records (218,186 with generated nonzero footprint area). `master/runtime-catalogue.json` contains per-layer merged checksums and links all three acquisition records; `runtime-scope.json` retains the exact projected union. Portable current inferred road profiles: 45,546 ways, SHA-256 `2c7a686c5d5fd53583c715092988a9561fc1feb1fccdf3ffaf3f4e93ba49b7c7`. These are visual inferred heights, not elevation-survey data. Previous catalogue/scope/profile archive is in `validation/runtime-history/south-153/master/`; previous master GeoJSON is recoverable at d1843f6. Candidate acquisition and pre-integration reference artifacts are preserved rather than rewritten as new evidence.

## Southern source-conflict evidence — 2026-11-16

The 14 priority cases retain public OSM way histories for 37 buildings/roads/water ways in `data/chennai/references/southern-conflicts/history/`. Each record includes its API URL, acquisition timestamp, response checksum, version/changeset IDs, tags and node IDs. Contributor identities are omitted. © OpenStreetMap contributors, ODbL-1.0. Cached history evidence is separate from the frozen 2026-11-14 runtime dataset; it does not update accepted geometry. Way histories do not contain historical node coordinates.

Per-case metadata records all contributing source acquisition dates, EPSG:32644 square bounds, geographic envelope, north-up orientation and metres/pixel. Source-rendered reference maps and actual flat production WebGL captures use identical bounds. No external map tiles or imagery were downloaded for this audit. Thirty-seven tag histories and available road node identities match the snapshot, but independent physical conflict review remains open.

The conflict cross-check reuses the checksum-verified Overture 2026-10-21.0 reference already acquired for the footprint audit. Thirteen target footprints are within its bounds and one is outside. Positive-area target intersections all have OSM lineage; no independent physical verification is claimed from a second distributor. Nearby Google/Microsoft detections are unverified and their lineage/dates remain in `reference-lineage.json`.

## South-02 source acquisition — 2026-11-16

`data/chennai/expansion/south-02/source/` retains ten GeoJSON layers from the same checksum-pinned Geofabrik PBF (2026-11-14T21:20:41Z). Acquisition took 399.187 seconds, no errors or invalid geometry. Whole features intersect the exact projected additional polygon; overhang does not imply generated coverage. Source hashes, bounds, CRS, stable cell IDs and license are recorded in acquisition/proposal metadata. The 34 768² north-up source maps in `south-02/references/` record 2.604167 m/pixel, layer IDs/counts and timestamps. OSM source fidelity does not certify physical currency, heights, widths or architectural recognition. This candidate is not integrated.

## South-02 installed acquisition

The second southern band uses the same pinned Geofabrik snapshot (2026-11-14T21:20:41Z; SHA-256 `8bd3841bec0eb4f758c6110ea943a71dedfcc5e78cfcb8a58f4922e41f7e33b9`). Acquisition finished 2026-11-16T10:09:29Z: 2,609 roads, 3,176 footprints, 48 water polygons, 30 waterways, two coastline ways, 76 green-space polygons, 30 landmarks and five boundaries; no new railways/building parts. Shared source IDs preserve geometry, tags and node IDs. Additional source/metadata/reference maps are in `data/chennai/expansion/south-02/`; master unique catalogue totals 48,110 roads / 221,344 building features.

All 35 rebuilt cells have matched OSM references and actual production WebGL maps. Geometry remains OSM/ODbL; untagged heights, road widths and vertical profiles remain inferred. The latest graph audit uses a declared 1 µm clipping grid to avoid numerical seams in the projected acquisition union. It preserves exact source nodes and never joins different roads by coordinate proximity. This affects topology analysis only, not source or rendered road geometry. Initial failed graph evidence is retained in `validation/south-02-iterations/graph-clipping/`.

## South-03 source acquisition

Acquired 2026-11-16 from the same pinned Geofabrik southern-zone snapshot (2026-11-14T21:20:41Z, SHA256 `8bd3841bec0eb4f758c6110ea943a71dedfcc5e78cfcb8a58f4922e41f7e33b9`). Source attribution: © OpenStreetMap contributors, ODbL-1.0. Full provenance and per-layer digests: `data/chennai/expansion/south-03/source/acquisition.json`. Exact projected selection and source-only references are retained alongside it. Source geometry remains EPSG:4326; metre geometry/reference maps use EPSG:32644 and north-up matched 2 km bounds. Every reference records acquisition time, scale, source IDs and license. No external imagery or inferred replacement footprints were added.

South-03 source layers are now merged into the installed catalogue. Shared OSM coordinates/tags/node IDs remain identical; newly added IDs total 1,144 road ways and 371 building features. The merged catalogue has 49,254 roads and 221,715 building features, with 221,714 unique rendered positive-area footprints. Exact source/catalogue/profile/manifest hashes and rollback commit are in `validation/south-03-integration.json`. The regional PBF and full master boundary are unchanged.

## Fort architectural reference review

Five additional Wikimedia images are preserved under `references/fort-orientation/`, with per-file attribution/license and checksum records. Three 2024 exterior photographs are one Pinakpani session, not independent directional corroboration. The source map is independently rendered at exact 200 m projected bounds; unscaled architectural photos are never treated as aligned map comparisons. Pinned/API footprint consistency does not verify a physical facade bearing. Live ASI failures and the non-directional archived monument list are recorded in `validation/fort-orientation/metrics.json`; no uncertain orientation was promoted.

St Mary's Church inside Fort St George now has a public-domain exterior reference (L.vivian.richard, original upload 2007), a dated Wikipedia architectural-reference revision and a linked 1905 Malden handbook in `references/st-marys-fort/`. The current OSM API request returned 403; no current-source cross-check is claimed. Modeling must retain the pinned 2026-11-14 footprint and distinguish published historical internal dimensions from inferred exterior heights.

### St Mary’s Church, Fort St George

Mapped building `w28746263` in `utm44-211-722` supplies the exact outline and local axes. The retained API response acquired at 12:10:09Z on 2026-11-16 passes its SHA-256 and differs from millimetre-rounded runtime source coordinates by at most 0.577 mm. A later request returned 403; the acquisition record now distinguishes the earlier successful bytes from that failure. This is source consistency, not independent survey evidence. The public-domain L.vivian.richard photograph, published west-tower/east-sanctuary description and 1905 Malden text inform the architectural study. All heights (31.8 m model top), roof subdivisions, openings and proportions are inferred. No source footprint was moved or rescaled to historical interior dimensions. Original reference, license and source metadata remain in `references/st-marys-fort/`.

### South-04 acquisition (subsequently installed)

Same pinned Geofabrik snapshot/hash as previous bands. `data/chennai/expansion/south-04/source/acquisition.json` records all ten layer hashes, selection, acquisition time and 393.700 s processing cost. The 115.279101 km² selection contains 759 roads and only four OSM building footprints; no unverified buildings are substituted. Exact source merge/coverage audit, 47 reference maps and the wider western-edge rationale are retained in the batch directory. Full master boundaries remain unchanged.

South-04 production integration preserves 49,991 road ways and 221,718 source building features (221,717 unique positive rendered footprints). Directed OSM coastline convention was checked against the OSM natural=coastline documentation; corrected envelope classification is independently checked against original directed segments. The rejected shared-reference error remains archived.

The central-scope change uses the same pinned PBF. A nodes-only place query recovered Valasaravakkam `n294073565` at 80.1752124 E, 13.0430231 N; its metadata is preserved in `focus/central-neighbourhoods/source-places.json`. All other requested locality anchors and named Boat Club/Rutland streets come from the retained source layers. Planning buffers/bounds are explicitly not administrative boundaries.

## Version-1 central focus (16 areas)

Valasaravakkam was explicitly deferred after the initial 17-location audit; that audit is preserved under `focus/central-neighbourhoods/history-with-valasaravakkam/`. All active anchor coordinates come from the retained OSM place nodes or the midpoint of the longest named Boat Club/Rutland street segment. The active boundary uses EPSG:32644 and the exact accepted western source-coverage edge. No new source geometry or inferred buildings were added for this delivery. Overview-map projection/scale/date and ODbL attribution are recorded in `coverage-reference.json`; exact source-polygon, transport and browser evidence is in the same focus directory.

## Roads-only visual detail layer (2026-11-16)

`public/world/road-details/` contains metadata sidecars for 246 retained runtime cells. `scripts/roads/catalogue.py` uses the pinned 2026-11-14T21:20:41Z Geofabrik/OSM PBF (SHA-256 `8bd3841bec0eb4f758c6110ea943a71dedfcc5e78cfcb8a58f4922e41f7e33b9`) and existing master roads. Extracted node search bounds are 80.13–80.33°E, 12.63–13.13°N, then associated to represented road segments. EPSG:32644, sector-local metres. Derived data remains ODbL with © OpenStreetMap contributors attribution.

428 traffic-signal and 206 crossing nodes occur in that search envelope; those counts are not rendered poles or validated current physical installations. Runtime uses only supported nearby candidates. Source widths/lanes are distinguished from class defaults. Road paint, inferred crossings, pole offsets/orientation, static signal models, divider appearance and wear are original stylized interpretations, not newly surveyed geographic facts. No road topology or source surface is changed. Procedural asphalt and paint shaders use no external imagery. The user's Messenger recording informed the muted asphalt/cream-paint art direction; no game texture or model was copied.
