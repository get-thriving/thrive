import fs from "node:fs";
import os from "node:os";
import path from "node:path";

import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";

const OFFICIAL = "https://app.example.org";
const SELF_HOSTED = "https://thrive.example.net";

const mocks = vi.hoisted(() => ({
  electron: null,
  checkServer: vi.fn(),
  report: vi.fn(),
}));

vi.mock("dotenv", () => ({ config: vi.fn() }));
vi.mock("@jupiter/shell/check-server", () => ({
  checkServer: mocks.checkServer,
}));
vi.mock("./src/telemetry.js", () => ({
  startTelemetry: () => ({ report: mocks.report }),
}));

/** A window, recording what it was asked to load and what it listens to. */
function aWindow() {
  const listeners = {};
  const win = {
    loadFile: vi.fn(),
    loadURL: vi.fn(),
    once: vi.fn(),
    show: vi.fn(),
    webContents: {
      on: (name, listener) => {
        listeners[name] = listener;
      },
      setWindowOpenHandler: (handler) => {
        listeners.windowOpen = handler;
      },
    },
    listeners,
  };
  return win;
}

/** Starts the main process as a packaged app with this user data folder. */
async function startApp({ userData, isPackaged = true }) {
  const handlers = {};
  const windows = [];
  mocks.electron = {
    app: {
      isPackaged,
      whenReady: () => Promise.resolve(),
      getPath: () => userData,
      getAppPath: () => "/Applications/Thrive.app",
      on: vi.fn(),
      quit: vi.fn(),
      exit: vi.fn(),
    },
    BrowserWindow: Object.assign(
      vi.fn(function BrowserWindow(options) {
        const win = aWindow();
        win.options = options;
        windows.push(win);
        return win;
      }),
      { getAllWindows: () => windows },
    ),
    ipcMain: {
      handle: (name, handler) => {
        handlers[name] = handler;
      },
    },
    shell: { openExternal: vi.fn() },
  };
  vi.resetModules();
  vi.doMock("electron", () => mocks.electron);
  await import("./main.js");
  await new Promise((done) => setTimeout(done, 0));
  return { handlers, win: windows[0], electron: mocks.electron };
}

const FROM_APP = { senderFrame: { url: "file:///app/dist/pick-server.html" } };
const FROM_SERVER = { senderFrame: { url: `${SELF_HOSTED}/app/workspace` } };

describe("the desktop app's main process", () => {
  let userData;

  beforeEach(() => {
    userData = fs.mkdtempSync(path.join(os.tmpdir(), "thrive-desktop-"));
    Object.assign(process.env, {
      FRONTDOOR_PATTERN:
        "/frontdoor?clientVersion=to-fill&appShell=desktop-electron&appDistribution=to-fill&initialWindowWidth=to-fill",
      VERSION: "1.2.3",
      HOSTED_GLOBAL_WEBUI_URL: OFFICIAL,
      INITIAL_WINDOW_WIDTH: "1200",
      INITIAL_WINDOW_HEIGHT: "800",
      DISTRIBUTION: "mac-store",
    });
    mocks.checkServer.mockReset();
    mocks.report.mockReset();
  });

  afterEach(() => {
    fs.rmSync(userData, { recursive: true, force: true });
  });

  function savedServer() {
    const file = path.join(userData, "thrive.config");
    return fs.existsSync(file)
      ? JSON.parse(fs.readFileSync(file, "utf8")).remoteHostWebUiUrl
      : null;
  }

  function saveServer(url) {
    fs.writeFileSync(
      path.join(userData, "thrive.config"),
      JSON.stringify({ version: "v1", remoteHostWebUiUrl: url }),
    );
  }

  it("opens the loader in a window of the size it was given", async () => {
    const { win } = await startApp({ userData });

    expect(win.options).toMatchObject({
      width: 1200,
      height: 800,
      show: false,
    });
    expect(win.options.webPreferences.preload).toMatch(/src\/preload\.js$/u);
    expect(win.loadFile).toHaveBeenCalledWith("dist/index.html");
  });

  describe("the server", () => {
    it("is the official one when none was picked", async () => {
      const { handlers } = await startApp({ userData });

      expect(handlers.getServerInfo(FROM_APP)).toEqual({
        serverUrl: OFFICIAL,
        hostedGlobalUrl: OFFICIAL,
      });
    });

    it("is the one picked before", async () => {
      saveServer(SELF_HOSTED);

      const { handlers } = await startApp({ userData });

      expect(handlers.getServerInfo(FROM_APP).serverUrl).toBe(SELF_HOSTED);
    });

    it("is the official one when an older version saved that", async () => {
      saveServer(`${OFFICIAL}/`);

      const { handlers } = await startApp({ userData });

      expect(handlers.getServerInfo(FROM_APP).serverUrl).toBe(OFFICIAL);
    });

    it("is the official one when what was saved cannot be read", async () => {
      vi.spyOn(console, "error").mockImplementation(() => undefined);
      fs.writeFileSync(path.join(userData, "thrive.config"), "{");

      const { handlers } = await startApp({ userData });

      expect(handlers.getServerInfo(FROM_APP).serverUrl).toBe(OFFICIAL);
    });

    it("is not kept by a development run", async () => {
      saveServer(SELF_HOSTED);
      mocks.checkServer.mockResolvedValue({
        result: "ok",
        serverUrl: "http://localhost:10020",
      });

      const { handlers } = await startApp({ userData, isPackaged: false });

      expect(handlers.getServerInfo(FROM_APP).serverUrl).toBe(OFFICIAL);
      await handlers.pickServer(FROM_APP, "http://localhost:10020");
      expect(savedServer()).toBe(SELF_HOSTED);
    });
  });

  it("builds the front door of the server, saying what app this is", async () => {
    saveServer(SELF_HOSTED);
    const { handlers } = await startApp({ userData });

    const url = new URL(await handlers.getWebUiUrl(FROM_APP, {}));
    const official = new URL(
      await handlers.getWebUiUrl(FROM_APP, { hostedGlobal: true }),
    );

    expect(url.origin).toBe(SELF_HOSTED);
    expect(url.pathname).toBe("/frontdoor");
    expect(Object.fromEntries(url.searchParams)).toMatchObject({
      clientVersion: "1.2.3",
      initialWindowWidth: "1200",
      appDistribution: "mac-store",
      appShell: "desktop-electron",
    });
    expect(official.origin).toBe(OFFICIAL);
  });

  describe("picking a server", () => {
    it("checks it, saves it and goes to it", async () => {
      mocks.checkServer.mockResolvedValue({
        result: "ok",
        serverUrl: SELF_HOSTED,
      });
      const { handlers, win } = await startApp({ userData });

      expect(await handlers.pickServer(FROM_APP, "thrive.example.net")).toEqual(
        {
          result: "ok",
          serverUrl: SELF_HOSTED,
        },
      );

      expect(mocks.checkServer).toHaveBeenCalledWith("thrive.example.net", {
        httpGet: expect.any(Function),
        allowHttp: false,
        clientVersion: "1.2.3",
      });
      expect(savedServer()).toBe(SELF_HOSTED);
      expect(win.loadURL).toHaveBeenCalledWith(
        expect.stringMatching(/^https:\/\/thrive\.example\.net\/frontdoor\?/u),
      );
    });

    it("forgets the server when the official one is picked", async () => {
      saveServer(SELF_HOSTED);
      mocks.checkServer.mockResolvedValue({
        result: "ok",
        serverUrl: OFFICIAL,
      });
      const { handlers } = await startApp({ userData });

      await handlers.pickServer(FROM_APP, OFFICIAL);

      expect(savedServer()).toBeNull();
    });

    it("keeps the server it has when the check fails", async () => {
      saveServer(SELF_HOSTED);
      mocks.checkServer.mockResolvedValue({ result: "error", errorMsg: "no" });
      const { handlers, win } = await startApp({ userData });

      expect(
        await handlers.pickServer(FROM_APP, "https://bad.example.org"),
      ).toEqual({ result: "error", errorMsg: "no" });
      expect(savedServer()).toBe(SELF_HOSTED);
      expect(win.loadURL).not.toHaveBeenCalled();
    });
  });

  describe("the id of the device", () => {
    async function idFor(options = {}) {
      const { handlers } = await startApp({ userData });
      const url = new URL(await handlers.getWebUiUrl(FROM_APP, options));
      return url.searchParams.get("deviceId");
    }

    it("is the same every time the app starts", async () => {
      const id = await idFor();

      expect(id).toMatch(/^[0-9a-f]{64}$/u);
      expect(await idFor()).toBe(id);
    });

    it("is another for each server, and for each install", async () => {
      const ours = await idFor();
      saveServer(SELF_HOSTED);
      expect(await idFor()).not.toBe(ours);
      expect(await idFor({ hostedGlobal: true })).toBe(ours);

      fs.rmSync(path.join(userData, "device-id"));

      expect(await idFor({ hostedGlobal: true })).not.toBe(ours);
    });

    it("is made again when what was kept is empty", async () => {
      fs.writeFileSync(path.join(userData, "device-id"), "");

      const id = await idFor();

      expect(id).toMatch(/^[0-9a-f]{64}$/u);
      expect(await idFor()).toBe(id);
    });

    it("is left out when it cannot be kept, and the app opens", async () => {
      vi.spyOn(console, "error").mockImplementation(() => undefined);
      fs.mkdirSync(path.join(userData, "device-id"));

      expect(await idFor()).toBeNull();
    });
  });

  describe("what the picked server's WebUI may ask for", () => {
    it("is the picker, and nothing else", async () => {
      const { handlers, win } = await startApp({ userData });

      handlers.openPicker(FROM_SERVER);
      expect(win.loadFile).toHaveBeenLastCalledWith("dist/pick-server.html");

      for (const name of [
        "exit",
        "getWebUiUrl",
        "getServerInfo",
        "checkServer",
        "pickServer",
      ]) {
        expect(() => handlers[name](FROM_SERVER, {}), name).toThrow(
          "Only the app's own pages may ask for that",
        );
      }
      expect(mocks.checkServer).not.toHaveBeenCalled();
    });

    it("does not include reporting to our Sentry", async () => {
      const { handlers } = await startApp({ userData });

      expect(handlers.report(FROM_SERVER, { type: "error" })).toBe(false);
      expect(mocks.report).not.toHaveBeenCalled();

      mocks.report.mockReturnValue(true);
      expect(handlers.report(FROM_APP, { type: "error" })).toBe(true);
    });
  });

  it("quits when an app page asks", async () => {
    const { handlers, electron } = await startApp({ userData });

    handlers.exit(FROM_APP);

    expect(electron.app.quit).toHaveBeenCalled();
  });

  describe("a link that opens a new window", () => {
    it.each([
      `${SELF_HOSTED}/docs`,
      "http://example.org",
      "mailto:support@example.org",
    ])("opens %s in the system's app for it", async (url) => {
      const { win, electron } = await startApp({ userData });

      expect(win.listeners.windowOpen({ url })).toEqual({ action: "deny" });
      expect(electron.shell.openExternal).toHaveBeenCalledWith(url);
    });

    it.each([
      "file:///etc/passwd",
      "smb://evil.example.org/share",
      "x-apple.systempreferences:com.apple.preference",
      "not a url",
    ])("does not hand %s to the system", async (url) => {
      const { win, electron } = await startApp({ userData });

      expect(win.listeners.windowOpen({ url })).toEqual({ action: "deny" });
      expect(electron.shell.openExternal).not.toHaveBeenCalled();
    });
  });

  describe("a server that fails", () => {
    it("shows the error page when the WebUI cannot be loaded", async () => {
      vi.spyOn(console, "error").mockImplementation(() => undefined);
      const { win } = await startApp({ userData });

      win.listeners["did-fail-load"](
        {},
        -105,
        "ERR_NAME_NOT_RESOLVED",
        `${SELF_HOSTED}/frontdoor`,
        true,
      );

      expect(win.loadFile).toHaveBeenLastCalledWith("dist/error.html", {
        query: {
          reason: "navigation",
          code: "-105",
          detail: "ERR_NAME_NOT_RESOLVED",
          url: `${SELF_HOSTED}/frontdoor`,
        },
      });
    });

    it("is not one when a load was only superseded, or a frame failed", async () => {
      const { win } = await startApp({ userData });

      win.listeners["did-fail-load"]({}, -3, "ERR_ABORTED", SELF_HOSTED, true);
      win.listeners["did-fail-load"]({}, -105, "x", SELF_HOSTED, false);

      expect(win.loadFile).toHaveBeenCalledTimes(1);
    });

    it("shows the error page when the WebUI answers with a 5xx", async () => {
      vi.spyOn(console, "error").mockImplementation(() => undefined);
      const { win } = await startApp({ userData });

      win.listeners["did-navigate"]({}, `${SELF_HOSTED}/app`, 200);
      win.listeners["did-navigate"]({}, "file:///app/dist/index.html", 500);
      expect(win.loadFile).toHaveBeenCalledTimes(1);

      win.listeners["did-navigate"]({}, `${SELF_HOSTED}/app`, 502);
      expect(win.loadFile).toHaveBeenLastCalledWith("dist/error.html", {
        query: { reason: "http", code: "502", url: `${SELF_HOSTED}/app` },
      });
    });
  });
});
