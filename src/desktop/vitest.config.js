import { defineConfig } from "vitest/config";

// The unit tests of the desktop app (ADR 0027), on Node as its main process
// runs, with Electron and Sentry mocked.
export default defineConfig({
  test: {
    environment: "node",
    include: ["main.test.js", "src/**/*.test.js", "forge/**/*.test.js"],
    restoreMocks: true,
  },
});
