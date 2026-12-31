import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";

const mocks = vi.hoisted(() => ({
  init: vi.fn(),
  captureException: vi.fn(),
  captureMessage: vi.fn(),
  readFileSync: vi.fn(),
}));

vi.mock("@sentry/electron/main", () => ({
  init: mocks.init,
  captureException: mocks.captureException,
  captureMessage: mocks.captureMessage,
}));
vi.mock("node:fs", () => ({ default: { readFileSync: mocks.readFileSync } }));

import { startTelemetry } from "./telemetry.js";

const OFFICIAL = "https://app.example.org";
const DSN = "https://key@sentry.example.org/1";

function built(config) {
  mocks.readFileSync.mockReturnValue(JSON.stringify(config));
}

describe("the desktop app's error reporting", () => {
  let serverUrl;
  const start = () =>
    startTelemetry({
      getServerUrl: () => serverUrl,
      hostedGlobalUrl: OFFICIAL,
      distribution: "mac-store",
    });

  beforeEach(() => {
    serverUrl = OFFICIAL;
    built({ dsn: DSN, environment: "production", release: "1.2.3" });
  });

  afterEach(() => {
    vi.clearAllMocks();
  });

  it("starts Sentry on the official server, with the build's settings", () => {
    start();

    expect(mocks.init).toHaveBeenCalledWith(
      expect.objectContaining({
        dsn: DSN,
        environment: "production",
        release: "1.2.3",
        ipcMode: 0,
      }),
    );
  });

  it("drops the values of local variables from what it sends", () => {
    start();
    const { integrations } = mocks.init.mock.calls[0][0];

    expect(
      integrations([{ name: "LocalVariablesAsync" }, { name: "Breadcrumbs" }]),
    ).toEqual([{ name: "Breadcrumbs" }]);
  });

  it("sends what a shell page reports", () => {
    const telemetry = start();

    expect(
      telemetry.report({ type: "error", name: "TypeError", message: "m" }),
    ).toBe(true);
    expect(mocks.captureException).toHaveBeenCalledWith(expect.any(Error));
  });

  it("does not start on a server that is not ours", () => {
    serverUrl = "https://thrive.example.net";

    const telemetry = start();

    expect(mocks.init).not.toHaveBeenCalled();
    expect(telemetry.report({ type: "error", message: "m" })).toBe(false);
  });

  it("does not start in a build that has no DSN", () => {
    built({ dsn: "" });

    start();

    expect(mocks.init).not.toHaveBeenCalled();
  });

  it("does not start when the build wrote no config", () => {
    vi.spyOn(console, "error").mockImplementation(() => undefined);
    mocks.readFileSync.mockImplementation(() => {
      throw new Error("ENOENT");
    });

    expect(start().report({ type: "error" })).toBe(false);
    expect(mocks.init).not.toHaveBeenCalled();
  });

  it("stops sending once the app is pointed at another server", () => {
    const telemetry = start();
    const { beforeSend } = mocks.init.mock.calls[0][0];

    expect(beforeSend({ server_name: "my-mac", message: "m" })).toEqual({
      message: "m",
    });

    serverUrl = "https://thrive.example.net";

    expect(beforeSend({ message: "m" })).toBeNull();
    expect(telemetry.report({ type: "error", message: "m" })).toBe(false);
  });
});
