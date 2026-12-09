import fs from "node:fs";
fs.mkdirSync("public/licenses", { recursive: true });
for (const name of ["LICENSE", "THIRD_PARTY_NOTICES.md", "DATA_SOURCES.md"])
  fs.copyFileSync(name, `public/licenses/${name}`);
fs.cpSync("LICENSES", "public/licenses/LICENSES", { recursive: true });
