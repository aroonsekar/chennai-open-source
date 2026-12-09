import fs from "node:fs";
import crypto from "node:crypto";
import path from "node:path";
const root = process.cwd();
const fail = (m) => {
  console.error(
    `Dataset check failed: ${m}\nExtract the matching chennai-runtime.zip into the project root, then run npm run data:verify.`,
  );
  process.exit(1);
};
if (!fs.existsSync("public/world/manifest.json"))
  fail("public/world/manifest.json is missing");
const manifest = JSON.parse(
  fs.readFileSync("public/world/manifest.json", "utf8"),
);
if (!Array.isArray(manifest.sectors) || !manifest.sectors.length)
  fail("empty sector catalogue");
for (const s of manifest.sectors) {
  for (const rel of [
    `public/world/${s.id}.json`,
    ...(s.compressedBytes ? [`public/world/${s.id}.json.gz`] : []),
    `public/world/road-details/${s.id}.json`,
  ])
    if (!fs.existsSync(rel)) fail(`missing ${rel}`);
}
for (const p of [
  "public/world/gameplay/network.json",
  "public/world/road-details/sites.json",
])
  if (!fs.existsSync(p)) fail(`missing ${p}`);
if (fs.existsSync("DATASET_MANIFEST.json")) {
  const release = JSON.parse(fs.readFileSync("DATASET_MANIFEST.json", "utf8"));
  if (release.sectors !== manifest.sectors.length)
    fail("sector count disagrees with release manifest");
  for (const [name, record] of Object.entries(release.files)) {
    const full = path.resolve(name);
    if (!full.startsWith(root + path.sep)) fail("unsafe manifest path");
    if (!fs.existsSync(full)) fail(`missing ${name}`);
    const raw = fs.readFileSync(full);
    if (
      raw.length !== record.bytes ||
      crypto.createHash("sha256").update(raw).digest("hex") !== record.sha256
    )
      fail(`checksum mismatch: ${name}`);
  }
  console.log(
    `Verified ${Object.keys(release.files).length} SHA-256 records; ${manifest.sectors.length} sectors.`,
  );
} else
  console.log(
    `Research checkout: ${manifest.sectors.length} sector/catalogue payloads present. No release checksum manifest; this is a presence check only.`,
  );
