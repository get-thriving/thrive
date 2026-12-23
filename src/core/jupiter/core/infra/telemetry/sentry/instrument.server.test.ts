// @vitest-environment node
import * as Sentry from "@sentry/react-router";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";

import { startLiveness } from "#/core/infra/telemetry/sentry/sentry-server";

vi.mock("@sentry/react-router", () => ({
  init: vi.fn(),
  consoleLoggingIntegration: vi.fn(() => "console"),
  rewriteFramesIntegration: vi.fn(() => "frames"),
  httpServerSpansIntegration: vi.fn(() => "spans"),
}));
vi.mock(
  "#/core/infra/telemetry/sentry/sentry-server",
  async (importOriginal) => ({
    ...(await importOriginal<
      typeof import("#/core/infra/telemetry/sentry/sentry-server")
    >()),
    startLiveness: vi.fn(),
  }),
);

async function instrument(env: Record<string, string | undefined>) {
  for (const [key, value] of Object.entries(env)) {
    vi.stubEnv(key, value);
  }
  vi.resetModules();
  await import("#/core/infra/telemetry/sentry/instrument.server");
}

const SERVER = { SENTRY_SERVICE: "webui", ENV: "production" };

describe("instrumenting the server", () => {
  const argv = process.argv[1];

  beforeEach(() => {
    vi.mocked(Sentry.init).mockClear();
    vi.mocked(startLiveness).mockClear();
    process.argv[1] = "/app/node_modules/.bin/react-router-serve";
  });

  afterEach(() => {
    process.argv[1] = argv;
    vi.unstubAllEnvs();
  });

  it("does nothing unless the telemetry is Sentry", async () => {
    await instrument({ ...SERVER, TELEMETRY: undefined });

    expect(Sentry.init).not.toHaveBeenCalled();
  });

  it("refuses to start with Sentry and no DSN", async () => {
    await expect(
      instrument({ ...SERVER, TELEMETRY: "sentry", SENTRY_DSN: "  " }),
    ).rejects.toThrow("webui: TELEMETRY=sentry needs a SENTRY_DSN");
  });

  it("leaves the package manager that starts the server out", async () => {
    process.argv[1] = "/usr/lib/node_modules/npm/bin/npx-cli.js";

    await instrument({ ...SERVER, TELEMETRY: "sentry", SENTRY_DSN: "x" });

    expect(Sentry.init).not.toHaveBeenCalled();
  });

  it("starts Sentry for the service, and proves the server is alive", async () => {
    await instrument({
      ...SERVER,
      TELEMETRY: "sentry",
      SENTRY_DSN: " https://key@sentry.example/1 ",
      UNIVERSE: "thrive",
      INSTANCE: "prod",
    });

    expect(Sentry.init).toHaveBeenCalledTimes(1);
    const options = vi.mocked(Sentry.init).mock
      .calls[0][0] as Sentry.NodeOptions;
    expect(options.dsn).toBe("https://key@sentry.example/1");
    expect(options.environment).toBe("production");
    expect(options.integrations).toEqual(["console", "frames", "spans"]);
    expect(options.shutdownTimeout).toBe(5000);
    expect(startLiveness).toHaveBeenCalledWith(Sentry, {
      service: "webui",
      release: expect.any(String),
    });
  });
});
