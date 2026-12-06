// Checks that every `@mui/icons-material/<Icon>` the web UI imports is in
// `optimizeDeps.include` of `vite.config.mts`.
//
// Vite pre-bundles what is listed there at startup. An icon that isn't is found
// while someone browses, which makes Vite re-bundle and reload mid-session, and
// the page then asks for files of the bundle before ("The file does not exist
// at .../.vite/deps/@mui_icons-material_X.js"), or ends up with two copies of
// React. So the list has to hold all of them.
//
//   node scripts/check-optimize-deps.mjs         fails and says what is missing
//   node scripts/check-optimize-deps.mjs --fix   adds what is missing
import fs from "node:fs";
import path from "node:path";
import { fileURLToPath } from "node:url";

const HERE = path.dirname(fileURLToPath(import.meta.url));
const WEBUI = path.resolve(HERE, "..");
const CORE = path.resolve(WEBUI, "../core/jupiter/core");
const VITE_CONFIG = path.join(WEBUI, "vite.config.mts");

// What the web UI is built from: its own routes and the core components that
// they pull in.
const SOURCE_ROOTS = [path.join(WEBUI, "app"), CORE];
const SKIPPED_DIRS = new Set(["node_modules", "build", ".react-router"]);
const ICON_IMPORT = /from\s+"(@mui\/icons-material\/[A-Za-z0-9]+)"/g;
const INCLUDE_BLOCK = /(include: \[\n)([\s\S]*?)(\n {4}\],)/;

function* sourceFiles(dir) {
  for (const entry of fs.readdirSync(dir, { withFileTypes: true })) {
    if (entry.isDirectory()) {
      if (!SKIPPED_DIRS.has(entry.name)) {
        yield* sourceFiles(path.join(dir, entry.name));
      }
    } else if (/\.(ts|tsx)$/.test(entry.name)) {
      yield path.join(dir, entry.name);
    }
  }
}

function importedIcons() {
  const icons = new Set();
  for (const root of SOURCE_ROOTS) {
    for (const file of sourceFiles(root)) {
      for (const match of fs.readFileSync(file, "utf8").matchAll(ICON_IMPORT)) {
        icons.add(match[1]);
      }
    }
  }
  return icons;
}

const config = fs.readFileSync(VITE_CONFIG, "utf8");
const block = config.match(INCLUDE_BLOCK);
if (block === null) {
  console.error(`Could not find optimizeDeps.include in ${VITE_CONFIG}`);
  process.exit(2);
}

const listed = new Set([...block[2].matchAll(/"([^"]+)"/g)].map((m) => m[1]));
const missing = [...importedIcons()].filter((icon) => !listed.has(icon)).sort();

if (missing.length === 0) {
  process.exit(0);
}

if (process.argv.includes("--fix")) {
  const all = [...new Set([...listed, ...missing])].sort();
  const body = all.map((entry) => `      "${entry}",`).join("\n");
  fs.writeFileSync(
    VITE_CONFIG,
    config.replace(INCLUDE_BLOCK, (_, open, __, close) => open + body + close),
  );
  console.log(`Added ${missing.length} icon(s) to optimizeDeps.include`);
  process.exit(0);
}

console.error(
  `optimizeDeps.include in src/webui/vite.config.mts is missing ${missing.length} icon(s):\n` +
    missing.map((icon) => `  ${icon}`).join("\n") +
    "\nAdd them, or run: node src/webui/scripts/check-optimize-deps.mjs --fix",
);
process.exit(1);
