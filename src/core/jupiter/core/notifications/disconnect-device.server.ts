import type { ApiClient } from "@jupiter/webapi-client";

import {
  loadDeviceCookie,
  saveDeviceCookie,
} from "#/core/users/sub/device/device-cookie.server";
import { currentDeviceId } from "#/core/users/sub/device/register-device.server";

/**
 * Stops the nudges to the device a request comes from, as whoever is signed in
 * there signs out (ADR 0032). Gives the cookie to set, or null for a device that
 * was getting none.
 *
 * Signing out works whatever happens here, so a failure is logged and goes no
 * further. What the device gets is kept, for when they sign in there again.
 */
export async function disconnectDevice(
  request: Request,
  getApiClient: () => Promise<ApiClient>,
  secure: boolean,
): Promise<string | null> {
  const { pushed, ...cookie } = await loadDeviceCookie(request);
  const deviceId = await currentDeviceId(request);
  if (pushed === undefined || deviceId === undefined) {
    return null;
  }
  try {
    const apiClient = await getApiClient();
    await apiClient.application.notificationsDisconnect({
      device_id: deviceId,
    });
  } catch (error) {
    // A redirect to the login page is a session that is over already.
    if (!(error instanceof Response)) {
      console.error("Could not disconnect the device", error);
    }
  }
  return await saveDeviceCookie(cookie, secure);
}
