import { AppPlatform, AppShell } from "@jupiter/webapi-client";
import { describe, expect, it } from "vitest";

import {
  defaultDeviceName,
  deviceKind,
  platformName,
} from "#/core/users/sub/device/device-name";

const CHROMIUM = "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0";

describe("platformName", () => {
  it.each([
    [AppPlatform.DESKTOP_MACOS, "Mac"],
    [AppPlatform.DESKTOP_WINDOWS, "Windows"],
    [AppPlatform.DESKTOP_LINUX, "Linux"],
    [AppPlatform.MOBILE_IOS, "iPhone"],
    [AppPlatform.TABLET_IOS, "iPad"],
    [AppPlatform.MOBILE_ANDROID, "Android phone"],
    [AppPlatform.TABLET_ANDROID, "Android tablet"],
    [AppPlatform.API, "Unknown"],
  ])("calls %s a %s", (platform, name) => {
    expect(platformName(platform)).toBe(name);
  });
});

describe("the name a device starts with", () => {
  it.each([
    [`${CHROMIUM} Safari/537.36`, "Chrome"],
    [`${CHROMIUM} Safari/537.36 Edg/131.0.0.0`, "Edge"],
    [`${CHROMIUM} Mobile Safari/537.36 EdgA/131.0.0.0`, "Edge"],
    [`${CHROMIUM} Safari/537.36 OPR/116.0.0.0`, "Opera"],
    [`SamsungBrowser/27.0 ${CHROMIUM} Safari/537.36`, "Samsung Internet"],
    ["Gecko/20100101 Firefox/133.0", "Firefox"],
    ["AppleWebKit/605.1.15 FxiOS/133.0 Mobile/15E148 Safari/605", "Firefox"],
    ["AppleWebKit/605.1.15 CriOS/131.0 Mobile/15E148 Safari/604", "Chrome"],
    ["AppleWebKit/605.1.15 Version/18.1 Safari/605.1.15", "Safari"],
    ["", "Browser"],
  ])("goes by the browser of %s", (userAgent, browser) => {
    expect(
      defaultDeviceName(
        AppShell.BROWSER,
        AppPlatform.DESKTOP_WINDOWS,
        userAgent,
      ),
    ).toBe(`${browser} on Windows`);
  });

  it("is ours for an app, and says when it is the web one", () => {
    expect(
      defaultDeviceName(
        AppShell.MOBILE_CAPACITOR,
        AppPlatform.MOBILE_IOS,
        CHROMIUM,
      ),
    ).toBe("Thrive on iPhone");
    expect(
      defaultDeviceName(
        AppShell.DESKTOP_ELECTRON,
        AppPlatform.DESKTOP_MACOS,
        CHROMIUM,
      ),
    ).toBe("Thrive on Mac");
    expect(
      defaultDeviceName(AppShell.PWA, AppPlatform.TABLET_ANDROID, CHROMIUM),
    ).toBe("Thrive web app on Android tablet");
  });
});

describe("what a device is", () => {
  it.each([
    [AppShell.BROWSER, "Browser on Linux"],
    [AppShell.PWA, "Installed web app on Linux"],
    [AppShell.DESKTOP_ELECTRON, "App on Linux, version 1.2.3"],
  ])("tells %s", (shell, kind) => {
    expect(
      deviceKind({
        app_shell: shell,
        app_platform: AppPlatform.DESKTOP_LINUX,
        app_version: "1.2.3",
      }),
    ).toBe(kind);
  });
});
