import { AppDistribution, AppPlatform, AppShell } from "@jupiter/webapi-client";
import { describe, expect, it } from "vitest";

import type { FrontDoorInfo } from "#/core/frontdoor";
import { bigScreenFor } from "#/core/infra/big-screen";

function on(
  appShell: AppShell,
  appPlatform: AppPlatform,
  initialWindowWidth?: number,
): FrontDoorInfo {
  return {
    clientVersion: "1",
    appShell,
    appPlatform,
    appDistribution: AppDistribution.WEB,
    initialWindowWidth,
  };
}

describe("bigScreenFor", () => {
  it.each([
    AppPlatform.DESKTOP_MACOS,
    AppPlatform.DESKTOP_WINDOWS,
    AppPlatform.DESKTOP_LINUX,
  ])("follows the window of a browser on %s", (platform) => {
    const desktop = on(AppShell.BROWSER, platform);

    expect(bigScreenFor(desktop, 900, true)).toBe(true);
    expect(bigScreenFor(desktop, 900, false)).toBe(false);
  });

  it("lays a browser out by its device otherwise", () => {
    expect(
      bigScreenFor(on(AppShell.PWA, AppPlatform.MOBILE_IOS), 900, true),
    ).toBe(false);
    expect(
      bigScreenFor(on(AppShell.BROWSER, AppPlatform.MOBILE_ANDROID), 900, true),
    ).toBe(false);
    expect(
      bigScreenFor(on(AppShell.BROWSER, AppPlatform.TABLET_IOS), 900, false),
    ).toBe(true);
    expect(
      bigScreenFor(
        on(AppShell.BROWSER, AppPlatform.TABLET_ANDROID),
        900,
        false,
      ),
    ).toBe(true);
    expect(bigScreenFor(on(AppShell.BROWSER, AppPlatform.API), 900, true)).toBe(
      false,
    );
    expect(bigScreenFor(on(AppShell.BROWSER, AppPlatform.MCP), 900, true)).toBe(
      false,
    );
  });

  it("follows the first window of the desktop app, big when it is not known", () => {
    const desktop = (width?: number) =>
      on(AppShell.DESKTOP_ELECTRON, AppPlatform.DESKTOP_MACOS, width);

    expect(bigScreenFor(desktop(1200), 900, false)).toBe(true);
    expect(bigScreenFor(desktop(800), 900, true)).toBe(false);
    expect(bigScreenFor(desktop(), 900, false)).toBe(true);
  });

  it("is a phone in the mobile app, and not a screen at all elsewhere", () => {
    expect(
      bigScreenFor(
        on(AppShell.MOBILE_CAPACITOR, AppPlatform.TABLET_IOS),
        900,
        true,
      ),
    ).toBe(false);
    expect(bigScreenFor(on(AppShell.API, AppPlatform.API), 900, true)).toBe(
      false,
    );
    expect(bigScreenFor(on(AppShell.MCP, AppPlatform.MCP), 900, true)).toBe(
      false,
    );
  });
});
