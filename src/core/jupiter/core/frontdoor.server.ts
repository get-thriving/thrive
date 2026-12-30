import { AppDistribution, AppPlatform, AppShell } from "@jupiter/webapi-client";
import { createCookie } from "react-router";

import { FRONTDOOR_COOKIE_NAME } from "#/core/infra/names";
import type { FrontDoorInfo } from "#/core/frontdoor";
import { FRONT_DOOR_INFO_SCHEMA } from "#/core/frontdoor";

export const frontDoorCookie = createCookie(FRONTDOOR_COOKIE_NAME, {
  maxAge: 60 * 60 * 24 * 365 * 20,
  path: "/",
  sameSite: "strict",
});

export async function saveFrontDoorInfo(info: FrontDoorInfo) {
  return await frontDoorCookie.serialize(info);
}

export async function loadFrontDoorInfo(
  serverVersion: string,
  cookie: string | null,
  userAgent: string | null,
): Promise<FrontDoorInfo> {
  if (cookie === null) {
    const { platform, distribution } = inferPlatformAndDistribution(userAgent);
    return {
      clientVersion: serverVersion,
      appShell: AppShell.BROWSER,
      appPlatform: platform,
      appDistribution: distribution,
      initialWindowWidth: undefined,
    };
  }

  const frontDoorInfoRaw = await frontDoorCookie.parse(cookie);

  const maybeFrontDoor = FRONT_DOOR_INFO_SCHEMA.safeParse(frontDoorInfoRaw);

  if (!maybeFrontDoor.success) {
    const { platform, distribution } = inferPlatformAndDistribution(userAgent);
    return {
      clientVersion: serverVersion,
      appShell: AppShell.BROWSER,
      appPlatform: platform,
      appDistribution: distribution,
      initialWindowWidth: undefined,
    };
  }

  return maybeFrontDoor.data;
}

export function inferPlatformAndDistribution(userAgent: string | null): {
  platform: AppPlatform;
  distribution: AppDistribution;
} {
  if (userAgent === null) {
    return {
      platform: AppPlatform.DESKTOP_MACOS,
      distribution: AppDistribution.WEB,
    };
  }

  // All that is asked of a user agent is whether it is a phone, a tablet or a
  // computer, and of which make. An Android tablet is the Android that does not
  // say "Mobile". An iPad says it is a Mac, unless the person asks for mobile
  // sites, and we can't tell the two apart.
  if (/iPhone|iPod/.test(userAgent)) {
    return {
      platform: AppPlatform.MOBILE_IOS,
      distribution: AppDistribution.APP_STORE,
    };
  } else if (/iPad/.test(userAgent)) {
    return {
      platform: AppPlatform.TABLET_IOS,
      distribution: AppDistribution.APP_STORE,
    };
  } else if (/Android/.test(userAgent)) {
    return {
      platform: /Mobile/.test(userAgent)
        ? AppPlatform.MOBILE_ANDROID
        : AppPlatform.TABLET_ANDROID,
      distribution: AppDistribution.GOOGLE_PLAY_STORE,
    };
  } else {
    return {
      platform: computerPlatform(userAgent),
      distribution: AppDistribution.WEB,
    };
  }
}

function computerPlatform(userAgent: string): AppPlatform {
  if (/Windows/.test(userAgent)) {
    return AppPlatform.DESKTOP_WINDOWS;
  } else if (/Linux|CrOS|X11/.test(userAgent)) {
    return AppPlatform.DESKTOP_LINUX;
  } else {
    return AppPlatform.DESKTOP_MACOS;
  }
}
