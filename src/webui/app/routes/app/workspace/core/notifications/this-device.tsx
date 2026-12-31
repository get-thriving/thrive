import type { ActionFunctionArgs, LoaderFunctionArgs } from "react-router";
import { data } from "react-router";
import { z } from "zod";
import { parseForm } from "zodix";
import { aGlobalError, noErrorNoData } from "@jupiter/core/infra/action-result";
import { getLoggedInApiClient } from "@jupiter/core/infra/api-clients.server";
import { handleActionApiError } from "@jupiter/core/infra/errors.server";
import { loadNotifications } from "@jupiter/core/notifications/load-notifications.server";
import { pushOffering } from "@jupiter/core/notifications/push-offering";
import {
  loadDeviceCookie,
  saveDeviceCookie,
} from "@jupiter/core/users/sub/device/device-cookie.server";
import { currentDeviceId } from "@jupiter/core/users/sub/device/register-device.server";

import { SERVICE_PROPERTIES } from "~/logic/config.server";

const FormSchema = z.object({
  // Reconnecting is the page's own doing, and turns nothing on.
  intent: z.enum(["turn-on", "reconnect"]),
  pushAddress: z.string(),
  // What to tell the address by later (`pushAddressMark`).
  mark: z.string(),
});

/**
 * Whether the device the page is open on can be offered notifications.
 *
 * It is the page that asks, on its own, so a failure is logged and goes no
 * further: an offer is not worth the page.
 */
export async function loader({ request }: LoaderFunctionArgs) {
  const apiClient = await getLoggedInApiClient(request);

  try {
    const [notifications, { devices }, deviceId] = await Promise.all([
      loadNotifications(apiClient),
      apiClient.users.deviceFind({}),
      currentDeviceId(request),
    ]);
    const device = devices.find((it) => it.device_id === deviceId);
    const settings = notifications?.notification_settings;

    return {
      offering: notifications && pushOffering(notifications),
      canBeOffered:
        device !== undefined &&
        // Someone who wants none on any device wants none here.
        (settings?.wants_habits_of_the_day ||
          settings?.wants_streak_last_call) === true &&
        // One they turned on before is theirs to turn on again.
        notifications?.devices.every(
          (it) => it.device_ref_id !== device.ref_id,
        ) === true,
    };
  } catch (error) {
    console.error("Could not tell whether to offer notifications", error);
    return { offering: null, canBeOffered: false };
  }
}

/** Says where the device the page is open on gets its pushes. */
export async function action({ request }: ActionFunctionArgs) {
  const apiClient = await getLoggedInApiClient(request);
  const form = await parseForm(request, FormSchema);
  const deviceId = await currentDeviceId(request);
  if (deviceId === undefined) {
    return aGlobalError("Open Thrive on this device again, then retry");
  }

  try {
    const args = { device_id: deviceId, push_address: form.pushAddress };
    if (form.intent === "turn-on") {
      await apiClient.application.notificationsTurnOn(args);
    } else {
      await apiClient.application.notificationsReconnect(args);
    }

    return data(noErrorNoData(), {
      headers: {
        "Set-Cookie": await saveDeviceCookie(
          { ...(await loadDeviceCookie(request)), pushed: form.mark },
          SERVICE_PROPERTIES.sessionCookieSecure,
        ),
      },
    });
  } catch (error) {
    if (form.intent === "reconnect") {
      // Not asked for by the person, and tried again when the page next opens.
      console.error("Could not reconnect the device", error);
      return noErrorNoData();
    }
    return handleActionApiError(error);
  }
}
