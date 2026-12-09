# Clean handoff and publication

The original research repository is private and contains historic third-party reference media. Deleting a file in a new commit does not remove it from Git history, other branches or existing PRs. **Do not make the research repository public as the release method.**

## Prepare without publishing

The historical full exporter requires the original research checkout and its master GIS inputs. It is not a supported command for regenerating all release packs from this source-only repository. In the research checkout:

```sh
npm ci
npm run release:prepare
```

This produces history-free archives and a staging tree under `artifacts/open-source/`. It uses explicit source/runtime/GIS selection, rejects symlinks, excludes `.git`, credentials, private research media and recordings, and writes checksums plus included/excluded inventories. It does not delete or rewrite the original repository, create remote repositories, send messages, or change visibility.

- `polam-right-source.zip`: original application/source tools, tests, docs, licences, own-game screenshots and no Git history.
- `chennai-runtime.zip`: matching playable ODbL dataset, optional inferred layer and data notices.
- `chennai-gis-source.zip`: optional retained master GIS layers and provenance; excludes raw PBF and historical media.
- `SHA256SUMS`, `release-manifest.json`: file inventories, checksums, provenance and exclusions.

The `staging/` directory contains the combined source + runtime and can be tested in isolation. It deliberately excludes the optional GIS pack so supported tests cannot accidentally depend on private research files.

```sh
cd artifacts/open-source/staging
npm ci
npm run data:verify
npm test
npm run build
npm run preview
# In another terminal: npm run test:release; npm run test:roads:browser; npm run test:walking
```

Before publishing, inspect `docs/release/AUDIT.md` and the exported inventory. Review the exact code licence, data attribution and remaining limitations. Automated secret scanning is useful but cannot prove the absence of every secret or legal issue.

## Publication checklist (owner authorised 9 December 2026)

1. Create a **new** empty public GitHub repository with an available name (for example `polam-right-open`; `polam-right` is already used by the private research repository). Keep the private research repository private.
2. Extract only `polam-right-source.zip` into a clean folder. Initialize a new Git history there; do not copy `.git` or push old refs.
3. Commit/push that source tree as the new repository's default branch. The provided `.gitignore` keeps runtime packs and generated outputs out of code history.
4. Upload the matching runtime/GIS archives and `SHA256SUMS` as release assets; replace the README's handoff-only download note with the actual release URL.
5. Enable the provided CI workflow. A code-only pull request gets a TypeScript check; full runtime tests/build are verified with the matching data before release. Do not label the type-only job as full gameplay validation.
6. Check a fresh download/clone using the published asset links. Preserve the separate data notices on any deployed site.
7. Share the repository and a short demo with the interested developer. Ask which data/modules would help their Chennai version. No message is sent by this workflow.

Publishing, changing default branches, merging existing stacked PRs or rewriting private history is not part of the preparation command.
