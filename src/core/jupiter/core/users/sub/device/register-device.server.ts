import {
  type ApiClient,
  AppDistribution,
  AppShell,
  type DeviceRegisterArgs,
  type User,
} from "@jupiter/webapi-client";
import { DateTime } from "luxon";

import { GLOBAL_PROPERTIES } from "#/core/config-server";
import {
  inferPlatformAndDistribution,
  loadFrontDoorInfo,
} from "#/core/frontdoor.server";
import {
  deviceIdFor,
  loadDeviceCookie,
  saveDeviceCookie,
} from "#/core/users/sub/device/device-cookie.server";
import { defaultDeviceName } from "#/core/users/sub/device/device-name";

async function frontDoorOf(request: Request) {
  return await loadFrontDoorInfo(
    GLOBAL_PROPERTIES.version,
    request.headers.get("Cookie"),
    request.headers.get("User-Agent"),
  );
}

/** The id of the device a request comes from, if it has one yet. */
export async function currentDeviceId(
  request: Request,
): Promise<string | undefined> {
  return deviceIdFor(
    await frontDoorOf(request),
    await loadDeviceCookie(request),
  );
}

/**
 * Puts the device a request comes from in the list of the user's (ADR 0031), once
 * a day and whenever something about it changes. Gives the cookie to set, or null
 * when there is nothing new.
 *
 * A failure is logged and goes no further: the list is not worth a page.
 */
export async function registerDevice(
  request: Request,
  apiClient: ApiClient,
  user: Pick<User, "ref_id" | "timezone">,
  secure: boolean,
): Promise<string | null> {
  try {
    const frontDoor = await frontDoorOf(request);
    const cookie = await loadDeviceCookie(request);
    const deviceId = deviceIdFor(frontDoor, cookie);
    if (deviceId === undefined) {
      return null;
    }

    const args: DeviceRegisterArgs = {
      device_id: deviceId,
      previous_device_id: frontDoor.deviceId ? cookie.id : undefined,
      ...whatItIs(frontDoor, request.headers.get("User-Agent")),
    };
    const today = DateTime.local({ zone: user.timezone }).toISODate();
    const registered = JSON.stringify([user.ref_id, today, args]);
    if (cookie.registered === registered) {
      return null;
    }

    await apiClient.users.deviceRegister(args);
    return await saveDeviceCookie({ id: cookie.id, registered }, secure);
  } catch (error) {
    console.error("Could not register the device", error);
    return null;
  }
}

function whatItIs(
  frontDoor: Awaited<ReturnType<typeof frontDoorOf>>,
  userAgent: string | null,
) {
  const shell = frontDoor.appShell;
  // A browser says what it is on every request, and an installed web app is one
  // too: what came through its front door is from the day it was installed.
  const inBrowser = shell === AppShell.BROWSER || shell === AppShell.PWA;
  const platform = inBrowser
    ? inferPlatformAndDistribution(userAgent).platform
    : frontDoor.appPlatform;
  return {
    default_name: defaultDeviceName(shell, platform, userAgent ?? ""),
    app_shell: shell,
    app_platform: platform,
    app_distribution: inBrowser
      ? AppDistribution.WEB
      : frontDoor.appDistribution,
    app_version: inBrowser
      ? GLOBAL_PROPERTIES.version
      : frontDoor.clientVersion,
  };
}
