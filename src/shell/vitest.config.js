import { resolve } from "node:path";

import { defineConfig } from "vitest/config";

// The unit tests of the shell (ADR 0027). The pages run on a browser-like page,
// with the fake adapter an app's build would put its own in place of, and the
// settings a local build gives them.
export default defineConfig({
  resolve: {
    alias: {
      "#adapter": resolve(import.meta.dirname, "testing/adapter.js"),
    },
  },
  define: {
    __SHELL_CONFIG__: JSON.stringify({
      clientVersion: "1.2.3",
      telemetry: { dsn: "", environment: "local" },
      allowHttp: true,
      loadTimeoutMs: 10_000,
    }),
  },
  test: {
    environment: "happy-dom",
    include: ["**/*.test.js"],
    exclude: ["**/node_modules/**"],
    restoreMocks: true,
  },
});
