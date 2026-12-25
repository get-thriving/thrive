import { describe, expect, it } from "vitest";

import { shellViteConfig } from "./vite.js";

const OPTIONS = {
  platform: "desktop",
  outDir: "/out",
  adapter: "/app/adapter.js",
  base: "./",
  title: "Thrive",
  clientVersion: "1.2.3",
  telemetry: { dsn: "https://k@sentry.example.org/1", environment: "prod" },
  config: { hostedGlobalWebUiUrl: "https://app.example.org" },
};

function shellConfigOf(config) {
  return JSON.parse(config.define.__SHELL_CONFIG__);
}

describe("building the shell's pages into an app", () => {
  it("puts in the app's adapter and its settings", () => {
    const config = shellViteConfig({ ...OPTIONS, isLocal: false });

    expect(config.resolve.alias).toEqual({ "#adapter": "/app/adapter.js" });
    expect(config.build.outDir).toBe("/out");
    expect(config.base).toBe("./");
    expect(shellConfigOf(config)).toEqual({
      hostedGlobalWebUiUrl: "https://app.example.org",
      clientVersion: "1.2.3",
      telemetry: OPTIONS.telemetry,
      allowHttp: false,
      loadTimeoutMs: 10_000,
    });
  });

  it("allows plain HTTP and waits longer only in a local build", () => {
    expect(
      shellConfigOf(shellViteConfig({ ...OPTIONS, isLocal: true })),
    ).toMatchObject({ allowHttp: true, loadTimeoutMs: 60_000 });
  });

  it("builds each of the three pages", () => {
    const inputs = shellViteConfig({ ...OPTIONS, isLocal: false }).build
      .rollupOptions.input;

    expect(inputs.map((input) => input.split("/").pop())).toEqual([
      "index.html",
      "error.html",
      "pick-server.html",
    ]);
  });
});
