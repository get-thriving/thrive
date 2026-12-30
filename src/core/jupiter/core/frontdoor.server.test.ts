import { AppDistribution, AppPlatform } from "@jupiter/webapi-client";
import { describe, expect, it } from "vitest";

import { inferPlatformAndDistribution } from "#/core/frontdoor.server";

describe("inferPlatformAndDistribution", () => {
  it.each([
    [
      "an iPhone",
      "Mozilla/5.0 (iPhone; CPU iPhone OS 18_1 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/18.1 Mobile/15E148 Safari/604.1",
      AppPlatform.MOBILE_IOS,
      AppDistribution.APP_STORE,
    ],
    [
      "an Android phone",
      "Mozilla/5.0 (Linux; Android 15; Pixel 9) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Mobile Safari/537.36",
      AppPlatform.MOBILE_ANDROID,
      AppDistribution.GOOGLE_PLAY_STORE,
    ],
    [
      "an iPad",
      "Mozilla/5.0 (iPad; CPU OS 18_1 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/18.1 Mobile/15E148 Safari/604.1",
      AppPlatform.TABLET_IOS,
      AppDistribution.APP_STORE,
    ],
    [
      "an Android tablet",
      "Mozilla/5.0 (Linux; Android 14; SM-X710) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36",
      AppPlatform.TABLET_ANDROID,
      AppDistribution.GOOGLE_PLAY_STORE,
    ],
    [
      "Chrome on an iPhone",
      "Mozilla/5.0 (iPhone; CPU iPhone OS 18_1 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) CriOS/131.0.6778.73 Mobile/15E148 Safari/604.1",
      AppPlatform.MOBILE_IOS,
      AppDistribution.APP_STORE,
    ],
    [
      "Firefox on an Android phone",
      "Mozilla/5.0 (Android 15; Mobile; rv:133.0) Gecko/133.0 Firefox/133.0",
      AppPlatform.MOBILE_ANDROID,
      AppDistribution.GOOGLE_PLAY_STORE,
    ],
  ])("takes %s for what it is", (_, userAgent, platform, distribution) => {
    expect(inferPlatformAndDistribution(userAgent)).toEqual({
      platform,
      distribution,
    });
  });

  it.each([
    [
      "a Mac",
      "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/18.1 Safari/605.1.15",
      AppPlatform.DESKTOP_MACOS,
    ],
    [
      "a Windows computer",
      "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36",
      AppPlatform.DESKTOP_WINDOWS,
    ],
    [
      "a Linux computer",
      "Mozilla/5.0 (X11; Linux x86_64; rv:133.0) Gecko/20100101 Firefox/133.0",
      AppPlatform.DESKTOP_LINUX,
    ],
    [
      "a Chromebook",
      "Mozilla/5.0 (X11; CrOS x86_64 14541.0.0) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36",
      AppPlatform.DESKTOP_LINUX,
    ],
    ["a browser that says nothing", null, AppPlatform.DESKTOP_MACOS],
  ])("takes %s for a computer on the web", (_, userAgent, platform) => {
    expect(inferPlatformAndDistribution(userAgent)).toEqual({
      platform,
      distribution: AppDistribution.WEB,
    });
  });
});
