import { AppPlatform, AppShell } from "@jupiter/webapi-client";

// Most browsers say they are also Chrome and Safari, so those come last. The
// ones on iPhones and iPads go by names of their own.
const BROWSERS: [RegExp, string][] = [
  [/Edg(e|A|iOS)?\//, "Edge"],
  [/OPR\/|OPT\//, "Opera"],
  [/SamsungBrowser\//, "Samsung Internet"],
  [/Firefox\/|FxiOS\//, "Firefox"],
  [/Chrome\/|CriOS\//, "Chrome"],
  [/Safari\//, "Safari"],
];

function browserName(userAgent: string): string {
  return BROWSERS.find(([says]) => says.test(userAgent))?.[1] ?? "Browser";
}

/** What people call the kind of machine a platform is. */
export function platformName(platform: AppPlatform): string {
  switch (platform) {
    case AppPlatform.DESKTOP_MACOS:
      return "Mac";
    case AppPlatform.DESKTOP_WINDOWS:
      return "Windows";
    case AppPlatform.DESKTOP_LINUX:
      return "Linux";
    case AppPlatform.MOBILE_IOS:
      return "iPhone";
    case AppPlatform.TABLET_IOS:
      return "iPad";
    case AppPlatform.MOBILE_ANDROID:
      return "Android phone";
    case AppPlatform.TABLET_ANDROID:
      return "Android tablet";
    case AppPlatform.API:
    case AppPlatform.MCP:
      return "Unknown";
  }
}

/**
 * What a device is called until the user names it, as "Chrome on Windows" or
 * "Thrive on iPhone".
 */
export function defaultDeviceName(
  shell: AppShell,
  platform: AppPlatform,
  userAgent: string,
): string {
  const on = platformName(platform);
  switch (shell) {
    case AppShell.BROWSER:
      return `${browserName(userAgent)} on ${on}`;
    case AppShell.PWA:
      return `Thrive web app on ${on}`;
    default:
      return `Thrive on ${on}`;
  }
}

/** What a device is, whatever the user calls it, as "Browser on Windows". */
export function deviceKind(device: {
  app_shell: AppShell;
  app_platform: AppPlatform;
  app_version: string;
}): string {
  const on = platformName(device.app_platform);
  switch (device.app_shell) {
    case AppShell.BROWSER:
      return `Browser on ${on}`;
    case AppShell.PWA:
      return `Installed web app on ${on}`;
    default:
      return `App on ${on}, version ${device.app_version}`;
  }
}
