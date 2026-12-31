import { AppPlatform, AppShell } from "@jupiter/webapi-client";

import type { FrontDoorInfo } from "#/core/frontdoor";

/**
 * Whether the app is laid out for a big screen, with the columns side by side,
 * rather than for a phone, one screen at a time. `wideWindow` is whether the
 * window is at least as wide as `mdBreakpointPx`, which only matters for a
 * desktop browser, whose window can be made any size.
 */
export function bigScreenFor(
  frontDoorInfo: FrontDoorInfo,
  mdBreakpointPx: number,
  wideWindow: boolean,
): boolean {
  switch (frontDoorInfo.appShell) {
    case AppShell.BROWSER:
    case AppShell.PWA:
      switch (frontDoorInfo.appPlatform) {
        case AppPlatform.DESKTOP_MACOS:
        case AppPlatform.DESKTOP_WINDOWS:
        case AppPlatform.DESKTOP_LINUX:
          return wideWindow;
        case AppPlatform.MOBILE_IOS:
        case AppPlatform.MOBILE_ANDROID:
          return false;
        case AppPlatform.TABLET_IOS:
        case AppPlatform.TABLET_ANDROID:
          return true;
        case AppPlatform.API:
          return false;
        case AppPlatform.MCP:
          return false;
      }
      break;
    case AppShell.DESKTOP_ELECTRON:
      if (frontDoorInfo.initialWindowWidth !== undefined) {
        return frontDoorInfo.initialWindowWidth > mdBreakpointPx;
      }
      return true;
    case AppShell.MOBILE_CAPACITOR:
      return false;
    case AppShell.API:
      return false;
    case AppShell.MCP:
      return false;
  }
  return true;
}
