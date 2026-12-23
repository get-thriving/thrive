import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";

import * as adapter from "./adapter.js";

describe("the desktop adapter", () => {
  let bridge;

  beforeEach(() => {
    bridge = {
      lifecycle: { exit: vi.fn() },
      pickServer: {
        getServerInfo: vi.fn().mockResolvedValue({ serverUrl: "s" }),
        getWebUiUrl: vi.fn().mockResolvedValue("u"),
        checkServer: vi.fn().mockResolvedValue({ result: "ok" }),
        pickServer: vi.fn().mockResolvedValue({ result: "ok" }),
      },
      shellTelemetry: { report: vi.fn().mockResolvedValue(true) },
    };
    vi.stubGlobal("window", bridge);
  });

  afterEach(() => {
    vi.unstubAllGlobals();
  });

  it("can quit the app, through the main process", async () => {
    expect(adapter.canExit).toBe(true);

    await adapter.exit();

    expect(bridge.lifecycle.exit).toHaveBeenCalled();
  });

  it("has nothing to do as a page loads", async () => {
    await expect(adapter.init()).resolves.toBeUndefined();
  });

  it("asks the main process, which owns the server, for everything else", async () => {
    expect(await adapter.getServerInfo()).toEqual({ serverUrl: "s" });
    expect(await adapter.getWebUiUrl({ hostedGlobal: true })).toBe("u");
    expect(bridge.pickServer.getWebUiUrl).toHaveBeenCalledWith({
      hostedGlobal: true,
    });
    await adapter.checkServer("https://a");
    expect(bridge.pickServer.checkServer).toHaveBeenCalledWith("https://a");
    await adapter.pickServer("https://b");
    expect(bridge.pickServer.pickServer).toHaveBeenCalledWith("https://b");
    await adapter.report({ type: "error" });
    expect(bridge.shellTelemetry.report).toHaveBeenCalledWith({
      type: "error",
    });
  });
});
