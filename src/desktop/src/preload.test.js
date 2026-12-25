import { readFileSync } from "node:fs";
import { resolve } from "node:path";

import { beforeEach, describe, expect, it, vi } from "vitest";

// A sandboxed preload is a script with Electron's `require`, not a module, so it
// is run as one, with a fake of the two things it takes from Electron.
const SOURCE = readFileSync(resolve(import.meta.dirname, "preload.js"), "utf8");

describe("the preload", () => {
  let exposed;
  let invoke;

  beforeEach(() => {
    exposed = {};
    invoke = vi.fn().mockResolvedValue("answer");
    const electron = {
      contextBridge: {
        exposeInMainWorld: (name, api) => {
          exposed[name] = api;
        },
      },
      ipcRenderer: { invoke },
    };
    new Function("require", SOURCE)(() => electron);
  });

  it("puts three bridges in the page, and nothing more", () => {
    expect(Object.keys(exposed)).toEqual([
      "lifecycle",
      "pickServer",
      "shellTelemetry",
    ]);
  });

  it("asks the main process for each, by name", async () => {
    await exposed.lifecycle.exit();
    await exposed.pickServer.getWebUiUrl({ hostedGlobal: true });
    await exposed.pickServer.getServerInfo();
    await exposed.pickServer.openPicker();
    await exposed.pickServer.checkServer("https://a");
    await exposed.pickServer.pickServer("https://b");
    await exposed.shellTelemetry.report({ type: "error" });

    expect(invoke.mock.calls).toEqual([
      ["exit"],
      ["getWebUiUrl", { hostedGlobal: true }],
      ["getServerInfo"],
      ["openPicker"],
      ["checkServer", "https://a"],
      ["pickServer", "https://b"],
      ["report", { type: "error" }],
    ]);
  });

  it("gives the page no way to send anything else", () => {
    for (const api of Object.values(exposed)) {
      for (const call of Object.values(api)) {
        expect(typeof call).toBe("function");
      }
    }
    expect(SOURCE).not.toMatch(/ipcRenderer\.(send|on)\b/u);
  });
});
