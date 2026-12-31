import { AppShell } from "@jupiter/webapi-client";

import type { FrontDoorInfo } from "#/core/frontdoor";
import {
  currentNativePushAddress,
  nativePushSupport,
  subscribeToNativePush,
} from "#/core/notifications/native-push";
import type { PushOffering } from "#/core/notifications/push-offering";
import type { PushSubscribed } from "#/core/notifications/push-subscribed";
import { PushSupport } from "#/core/notifications/push-support";
import {
  currentWebPushAddress,
  subscribeToWebPush,
  webPushSupport,
} from "#/core/notifications/web-push";

// The page can be in a browser, whose push service it uses, or in an app of ours,
// which has the one of the phone (ADR 0032). All of these ask the device, so they
// are only for once the page runs on one.

export async function pushSupport(
  frontDoor: FrontDoorInfo,
  offering: PushOffering,
): Promise<PushSupport> {
  switch (frontDoor.appShell) {
    case AppShell.BROWSER:
    case AppShell.PWA:
      return offering.publicKey === null ? PushSupport.NONE : webPushSupport();
    case AppShell.MOBILE_CAPACITOR:
      return await nativePushSupport(frontDoor, offering.channels);
    default:
      return PushSupport.NOT_IN_APP;
  }
}

/**
 * Asks the person to allow notifications, if they have not yet, and has the
 * device take our pushes. It has to come from a click, or browsers don't ask.
 */
export async function subscribeToPush(
  frontDoor: FrontDoorInfo,
  offering: PushOffering,
): Promise<PushSubscribed> {
  if (frontDoor.appShell === AppShell.MOBILE_CAPACITOR) {
    return await subscribeToNativePush(frontDoor);
  }
  return await subscribeToWebPush(offering.publicKey ?? "");
}

/** Where the device gets our pushes now, if it does. It asks the person nothing. */
export async function currentPushAddress(
  frontDoor: FrontDoorInfo,
): Promise<string | undefined> {
  switch (frontDoor.appShell) {
    case AppShell.BROWSER:
    case AppShell.PWA:
      return await currentWebPushAddress();
    case AppShell.MOBILE_CAPACITOR:
      return await currentNativePushAddress(frontDoor);
    default:
      return undefined;
  }
}
