import path from "node:path";
import { fileURLToPath } from "node:url";

import { defineConfig } from "vitest/config";

const HERE = path.dirname(fileURLToPath(import.meta.url));
const CORE_DIR = path.resolve(HERE, "../core/jupiter/core");

// Where the page's links point. The build reads them from the environment and
// `src/Config.global`; the tests have their own, so that they never depend on it.
const TEST_LANDING_LINKS = {
  appUrl: "https://app.example.com",
  docsUrl: "https://docs.example.com",
  communityUrl: "https://community.example.com",
  sourceUrl: "https://source.example.com",
  supportEmail: "support@example.com",
  linkTermsUrl: "https://example.com/terms",
  linkPrivacyUrl: "https://example.com/privacy",
  linkRefundsUrl: "https://example.com/refunds",
};

// Who provides Thrive, for the legal pages; the build reads it from `src/Config.global`.
const TEST_LANDING_COMPANY = {
  name: "Example Ltd",
  id: "12345678",
  address: "1 Example Street, Example City",
};

// The unit tests of the app (ADR 0027). They run with the same aliases as the
// app, without the React Router plugin, on a browser-like page.
export default defineConfig({
  define: {
    __LANDING_LINKS__: JSON.stringify(TEST_LANDING_LINKS),
    __LANDING_COMPANY__: JSON.stringify(TEST_LANDING_COMPANY),
  },
  resolve: {
    alias: [
      { find: /^~\//, replacement: `${path.resolve(HERE, "app")}/` },
      {
        find: /^@assets\//,
        replacement: `${path.resolve(HERE, "../../assets")}/`,
      },
      { find: /^#\/core\//, replacement: `${CORE_DIR}/` },
      { find: /^@jupiter\/core\//, replacement: `${CORE_DIR}/` },
    ],
  },
  test: {
    environment: "happy-dom",
    include: ["app/**/*.test.{ts,tsx}"],
    setupFiles: [path.join(CORE_DIR, "testing/setup.ts")],
  },
});
