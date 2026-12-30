import path from "node:path";
import { fileURLToPath } from "node:url";

import { defineConfig } from "vitest/config";

const HERE = path.dirname(fileURLToPath(import.meta.url));
const CORE_DIR = path.resolve(HERE, "../core/jupiter/core");

// The unit tests of the app (ADR 0027). They run with the same aliases as the
// app, without the React Router plugin, on a browser-like page.
export default defineConfig({
  resolve: {
    alias: [
      { find: /^~\//, replacement: `${path.resolve(HERE, "app")}/` },
      { find: /^#\/core\//, replacement: `${CORE_DIR}/` },
      { find: /^@jupiter\/core\//, replacement: `${CORE_DIR}/` },
    ],
  },
  test: {
    environment: "happy-dom",
    include: ["app/**/*.test.{ts,tsx}", "public/**/*.test.js"],
    setupFiles: [path.join(CORE_DIR, "testing/setup.ts")],
  },
});
