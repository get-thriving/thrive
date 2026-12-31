import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";

const OFFICIAL = "https://app.example.org";
const SELF_HOSTED = "https://thrive.example.net";

const mocks = vi.hoisted(() => ({
  platform: "ios",
  device: { platform: "ios", model: "iPhone15,2" },
  getId: vi.fn(),
  saved: {},
  http: vi.fn(),
  hideSplash: vi.fn(),
  closeNativeSdk: vi.fn(),
  sentryInit: vi.fn(),
  captureException: vi.fn(),
  checkServer: vi.fn(),
}));

vi.mock("@jupiter/shell/check-server", () => ({
  checkServer: mocks.checkServer,
}));

vi.mock("@capacitor/core", () => ({
  Capacitor: { getPlatform: () => mocks.platform },
  CapacitorHttp: { get: mocks.http },
  registerPlugin: () => ({ closeNativeSdk: mocks.closeNativeSdk }),
}));
vi.mock("@capacitor/device", () => ({
  Device: { getInfo: async () => mocks.device, getId: mocks.getId },
}));
vi.mock("@capacitor/preferences", () => ({
  Preferences: {
    get: async ({ key }) => ({ value: mocks.saved[key] ?? null }),
    set: async ({ key, value }) => {
      mocks.saved[key] = value;
    },
    remove: async ({ key }) => {
      delete mocks.saved[key];
    },
  },
}));
vi.mock("@capacitor/splash-screen", () => ({
  SplashScreen: { hide: mocks.hideSplash },
}));
vi.mock("@sentry/capacitor", () => ({
  init: mocks.sentryInit,
  captureException: mocks.captureException,
}));

import * as adapter from "./adapter.js";

function frontDoorParams(url) {
  return Object.fromEntries(new URL(url).searchParams);
}

describe("the mobile adapter", () => {
  beforeEach(() => {
    mocks.platform = "ios";
    mocks.device = { platform: "ios", model: "iPhone15,2" };
    mocks.saved = {};
    mocks.getId.mockReset().mockResolvedValue({ identifier: "phone-1" });
    mocks.http.mockReset();
    mocks.checkServer.mockReset();
    mocks.sentryInit.mockReset();
    mocks.closeNativeSdk.mockReset().mockResolvedValue(undefined);
    mocks.hideSplash.mockReset().mockResolvedValue(undefined);
  });

  afterEach(() => {
    vi.unstubAllGlobals();
  });

  it("cannot quit the app, which a phone does itself", async () => {
    expect(adapter.canExit).toBe(false);
    await expect(adapter.exit()).resolves.toBeUndefined();
  });

  describe("the server", () => {
    it("is the official one until another is picked", async () => {
      expect(await adapter.getServerInfo()).toEqual({
        serverUrl: OFFICIAL,
        hostedGlobalUrl: OFFICIAL,
      });

      mocks.saved.serverUrl = SELF_HOSTED;

      expect((await adapter.getServerInfo()).serverUrl).toBe(SELF_HOSTED);
    });
  });

  describe("the front door", () => {
    it.each([
      [
        "ios",
        { platform: "ios", model: "iPhone15,2" },
        "mobile-ios",
        "app-store",
      ],
      [
        "ios",
        { platform: "ios", model: "iPad13,4" },
        "tablet-ios",
        "app-store",
      ],
    ])(
      "says what device it is on %s (%o)",
      async (platform, device, appPlatform, appDistribution) => {
        mocks.platform = platform;
        mocks.device = device;

        const params = frontDoorParams(
          await adapter.getWebUiUrl({ hostedGlobal: false }),
        );

        expect(params).toMatchObject({
          clientVersion: "1.2.3",
          appShell: "mobile-capacitor",
          appPlatform,
          appDistribution,
          shellFeatures:
            "local-picker,external-browser,native-sign-in,push-notifications",
        });
      },
    );

    it.each([
      ["android", true, true],
      // It crashes if it asks for pushes with no Firebase to get them from.
      ["android", false, false],
      ["ios", false, true],
    ])(
      "says %s gets pushes, with Firebase in the build %s: %s",
      async (platform, hasFirebase, says) => {
        mocks.platform = platform;
        vi.stubGlobal("__SHELL_CONFIG__", { ...__SHELL_CONFIG__, hasFirebase });
        vi.resetModules();
        const ofBuild = await import("./adapter.js");

        const params = frontDoorParams(
          await ofBuild.getWebUiUrl({ hostedGlobal: false }),
        );

        expect(params.shellFeatures.split(",")).toEqual([
          "local-picker",
          "external-browser",
          "native-sign-in",
          ...(says ? ["push-notifications"] : []),
        ]);
      },
    );

    it("tells an Android phone from a tablet by the size of its screen", async () => {
      mocks.platform = "android";
      mocks.device = { platform: "android" };
      // A WebView gives the screen in CSS pixels, which are dp, whatever the
      // density of the screen.
      const screen = (width, height) =>
        Object.defineProperties(window, {
          screen: { value: { width, height }, configurable: true },
          devicePixelRatio: { value: 2.625, configurable: true },
        });

      // A phone, and a tablet held either way.
      screen(411, 891);
      const phone = frontDoorParams(
        await adapter.getWebUiUrl({ hostedGlobal: false }),
      );
      screen(800, 1280);
      const tablet = frontDoorParams(
        await adapter.getWebUiUrl({ hostedGlobal: false }),
      );
      screen(1280, 800);
      const turned = frontDoorParams(
        await adapter.getWebUiUrl({ hostedGlobal: false }),
      );

      expect(phone).toMatchObject({
        appPlatform: "mobile-android",
        appDistribution: "google-play-store",
      });
      expect(tablet.appPlatform).toBe("tablet-android");
      expect(turned.appPlatform).toBe("tablet-android");
    });

    it("gives each server an id of its own for the phone, never the phone's", async () => {
      mocks.saved.serverUrl = SELF_HOSTED;

      const theirs = await adapter.getWebUiUrl({ hostedGlobal: false });
      const ours = await adapter.getWebUiUrl({ hostedGlobal: true });

      expect(frontDoorParams(theirs).deviceId).toMatch(/^[0-9a-f]{64}$/u);
      expect(frontDoorParams(ours).deviceId).toMatch(/^[0-9a-f]{64}$/u);
      expect(frontDoorParams(theirs).deviceId).not.toBe(
        frontDoorParams(ours).deviceId,
      );
      expect(theirs + ours).not.toContain("phone-1");
    });

    it("opens without an id when the phone won't give one", async () => {
      vi.spyOn(console, "error").mockImplementation(() => undefined);
      mocks.getId.mockRejectedValue(new Error("not on this phone"));

      const params = frontDoorParams(
        await adapter.getWebUiUrl({ hostedGlobal: false }),
      );

      expect(params.appPlatform).toBe("mobile-ios");
      expect(params).not.toHaveProperty("deviceId");
    });

    it("is the picked server's, or the official one's when asked", async () => {
      mocks.saved.serverUrl = SELF_HOSTED;

      expect(
        new URL(await adapter.getWebUiUrl({ hostedGlobal: false })).origin,
      ).toBe(SELF_HOSTED);
      expect(
        new URL(await adapter.getWebUiUrl({ hostedGlobal: true })).origin,
      ).toBe(OFFICIAL);
    });
  });

  describe("checking a server", () => {
    it("asks it through the native HTTP stack, not following redirects", async () => {
      mocks.checkServer.mockResolvedValue({ result: "ok", serverUrl: "x" });
      mocks.http.mockResolvedValue({ status: 301, headers: undefined });

      await adapter.checkServer("thrive.example.net");
      const [input, { httpGet, allowHttp, clientVersion }] =
        mocks.checkServer.mock.calls[0];

      expect([input, allowHttp, clientVersion]).toEqual([
        "thrive.example.net",
        false,
        "1.2.3",
      ]);
      expect(await httpGet(`${SELF_HOSTED}/healthz`)).toEqual({
        status: 301,
        headers: {},
      });
      expect(mocks.http).toHaveBeenCalledWith({
        url: `${SELF_HOSTED}/healthz`,
        disableRedirects: true,
      });
    });
  });

  describe("picking a server", () => {
    let location;

    beforeEach(() => {
      location = { href: "" };
      vi.stubGlobal("location", location);
    });

    it("saves a server that checks out, and loads it", async () => {
      const checked = { result: "ok", serverUrl: SELF_HOSTED };

      const res = await pickWith(checked);

      expect(res).toEqual(checked);
      expect(mocks.saved.serverUrl).toBe(SELF_HOSTED);
      expect(location.href).toBe("index.html");
    });

    it("forgets the server when the official one is picked", async () => {
      mocks.saved.serverUrl = SELF_HOSTED;

      await pickWith({ result: "ok", serverUrl: `${OFFICIAL}/` });

      expect(mocks.saved).toEqual({});
    });

    it("keeps the server it has when the check fails", async () => {
      mocks.saved.serverUrl = SELF_HOSTED;

      const res = await pickWith({ result: "error", errorMsg: "no" });

      expect(res).toEqual({ result: "error", errorMsg: "no" });
      expect(mocks.saved.serverUrl).toBe(SELF_HOSTED);
      expect(location.href).toBe("");
    });
  });

  describe("reporting errors", () => {
    it("starts on the official server, leaving uncaught errors to the pages", async () => {
      await adapter.init();

      expect(mocks.sentryInit).toHaveBeenCalledWith(
        expect.objectContaining({
          dsn: "https://key@sentry.example.org/1",
          release: "1.2.3",
        }),
      );
      const { integrations } = mocks.sentryInit.mock.calls[0][0];
      expect(
        integrations([{ name: "GlobalHandlers" }, { name: "Breadcrumbs" }]),
      ).toEqual([{ name: "Breadcrumbs" }]);
      expect(mocks.hideSplash).toHaveBeenCalled();
      expect(adapter.report({ type: "error", message: "m" })).toBe(true);
    });

    it("shuts down the native SDK on a server that is not ours", async () => {
      mocks.saved.serverUrl = SELF_HOSTED;

      await adapter.init();

      expect(mocks.sentryInit).not.toHaveBeenCalled();
      expect(mocks.closeNativeSdk).toHaveBeenCalled();
      expect(mocks.hideSplash).toHaveBeenCalled();
    });

    it("hides the splash screen even when reporting cannot start", async () => {
      vi.spyOn(console, "error").mockImplementation(() => undefined);
      mocks.sentryInit.mockImplementation(() => {
        throw new Error("no native SDK");
      });

      await adapter.init();

      expect(mocks.hideSplash).toHaveBeenCalled();
    });
  });
});

/** Picks a server whose check, the shared one tested there, gives `checked`. */
async function pickWith(checked) {
  mocks.checkServer.mockResolvedValue(checked);
  return adapter.pickServer("what the person typed");
}
