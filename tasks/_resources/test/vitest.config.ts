// The vitest config for the unit tests of every TypeScript and JavaScript package
// (`mise run test`).
//
// Each package with tests is a project and keeps its own config (aliases,
// environment). Coverage is measured once, over all of them, and over every source
// file of every package, whether a test imported it or not: the total is the
// coverage of the code base and not only of what was tested.
import path from "node:path";
import { fileURLToPath } from "node:url";

import { defineConfig } from "vitest/config";

const ROOT = path.resolve(
  path.dirname(fileURLToPath(import.meta.url)),
  "../../..",
);
const OUT = path.join(ROOT, ".build-cache/test");

export default defineConfig({
  root: ROOT,
  test: {
    projects: [
      "src/core",
      "src/webui",
      "src/published",
      "src/landing",
      "src/shell",
      "src/desktop",
      "src/mobile",
    ],
    reporters: ["verbose", "junit"],
    outputFile: {
      junit: path.join(OUT, "ts-junit.xml"),
    },
    coverage: {
      provider: "v8",
      reportsDirectory: path.join(OUT, "coverage/ts"),
      reporter: ["json-summary", "json", "html"],
      // Shown even when a test fails, so the run always ends with its numbers.
      reportOnFailure: true,
      include: [
        "src/core/jupiter/**/*.{ts,tsx}",
        "src/webui/app/**/*.{ts,tsx}",
        "src/webui/public/**/*.js",
        "src/published/app/**/*.{ts,tsx}",
        "src/landing/app/**/*.{ts,tsx}",
        "src/shell/{lib,pages}/**/*.js",
        "src/desktop/{main.js,src/**/*.js,forge/**/*.js}",
        "src/mobile/src/**/*.js",
      ],
      exclude: [
        "**/*.test.*",
        // What tests are built on, which is not tested itself (ADR 0027).
        "**/testing/**",
        "**/*.d.ts",
        "**/node_modules/**",
        "**/build/**",
      ],
    },
  },
});
