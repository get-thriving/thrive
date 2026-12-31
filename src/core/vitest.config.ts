import path from "node:path";
import { fileURLToPath } from "node:url";

import { defineConfig } from "vitest/config";

const HERE = path.dirname(fileURLToPath(import.meta.url));

export default defineConfig({
  resolve: {
    alias: {
      "#/core": path.join(HERE, "jupiter/core"),
    },
  },
  test: {
    // A browser-like page for every test, as components need one (ADR 0027).
    // A test of server code can ask for Node with `// @vitest-environment node`.
    environment: "happy-dom",
    include: ["jupiter/core/**/*.test.{ts,tsx}"],
    setupFiles: [path.join(HERE, "jupiter/core/testing/setup.ts")],
  },
});
