import { describe, expect, it } from "vitest";

import { isPackageManagerProcess } from "#/core/infra/sentry/process-kind.mjs";

describe("isPackageManagerProcess", () => {
  it.each([
    "/usr/local/lib/node_modules/npm/bin/npx-cli.js",
    "/usr/local/lib/node_modules/npm/bin/npm-cli.js",
    "/home/u/.nvm/versions/node/v22/bin/npx",
    "C:\\Program Files\\nodejs\\node_modules\\npm\\bin\\npx-cli.js",
    "/usr/lib/node_modules/pnpm/bin/pnpm.cjs",
  ])("is true for %s", (script) => {
    expect(isPackageManagerProcess(script)).toBe(true);
  });

  it.each([
    "/app/node_modules/.bin/react-router-serve",
    "/app/node_modules/@react-router/serve/bin.js",
    "/app/src/webui/build/server/index.js",
    undefined,
  ])("is false for the server, %s", (script) => {
    expect(isPackageManagerProcess(script)).toBe(false);
  });
});
