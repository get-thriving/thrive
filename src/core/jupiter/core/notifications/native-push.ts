import { AppPlatform, PushChannel } from "@jupiter/webapi-client";

import {
  type FrontDoorInfo,
  hasShellFeature,
  ShellFeature,
} from "#/core/frontdoor";
import type { PushSubscribed } from "#/core/notifications/push-subscribed";
import { PushSupport } from "#/core/notifications/push-support";

// The pushes of the mobile app, through the plugin of its shell. It is loaded only
// once it is needed, as browsers have no use for it.

// That the person turned them on in this app. The phone can't tell: Android before
// 13 allows them to every app from the start.
const TURNED_ON_KEY = "native-push-turned-on";

// What people see in the settings of an Android phone, and can turn off there. The
// WebAPI sends with this id (`firebase_push.py`).
const ANDROID_CHANNEL = {
  id: "nudges",
  name: "Nudges",
  description: "Habits left for today, and streaks about to end",
  importance: 4,
} as const;

// A phone with no network may never answer.
const TOKEN_TIMEOUT_MS = 20_000;

/** The way pushes get to the mobile app on a platform. */
export function nativePushChannel(
  platform: AppPlatform,
): PushChannel | undefined {
  switch (platform) {
    case AppPlatform.MOBILE_IOS:
    case AppPlatform.TABLET_IOS:
      return PushChannel.APPLE;
    case AppPlatform.MOBILE_ANDROID:
    case AppPlatform.TABLET_ANDROID:
      return PushChannel.FIREBASE;
    default:
      return undefined;
  }
}

export async function nativePushSupport(
  frontDoor: FrontDoorInfo,
  channels: PushChannel[],
): Promise<PushSupport> {
  const channel = nativePushChannel(frontDoor.appPlatform);
  if (channel === undefined || !channels.includes(channel)) {
    return PushSupport.NOT_IN_APP;
  }
  if (!hasShellFeature(frontDoor, ShellFeature.PUSH_NOTIFICATIONS)) {
    return PushSupport.OUTDATED_APP;
  }
  const { PushNotifications } = await import("@capacitor/push-notifications");
  const { receive } = await PushNotifications.checkPermissions();
  return receive === "denied" ? PushSupport.BLOCKED_IN_APP : PushSupport.READY;
}

export async function subscribeToNativePush(
  frontDoor: FrontDoorInfo,
): Promise<PushSubscribed> {
  try {
    const { PushNotifications } = await import("@capacitor/push-notifications");
    const { receive } = await PushNotifications.requestPermissions();
    if (receive !== "granted") {
      return { outcome: "not-allowed" };
    }
    const pushAddress = await register(frontDoor.appPlatform);
    window.localStorage.setItem(TURNED_ON_KEY, "yes");
    return { outcome: "subscribed", pushAddress };
  } catch (error) {
    console.error("Could not register for pushes", error);
    return { outcome: "failed" };
  }
}

export async function currentNativePushAddress(
  frontDoor: FrontDoorInfo,
): Promise<string | undefined> {
  if (
    !hasShellFeature(frontDoor, ShellFeature.PUSH_NOTIFICATIONS) ||
    window.localStorage.getItem(TURNED_ON_KEY) === null
  ) {
    return undefined;
  }
  const { PushNotifications } = await import("@capacitor/push-notifications");
  const { receive } = await PushNotifications.checkPermissions();
  return receive === "granted"
    ? await register(frontDoor.appPlatform)
    : undefined;
}

/**
 * Calls back with what a notification opens, when one is tapped. A tap that opened
 * the app waits in the shell for this, however long the page takes to be there.
 * Gives what stops it.
 */
export function onNativePushTap(onTap: (path: unknown) => void): () => void {
  const listening = import("@capacitor/push-notifications").then(
    ({ PushNotifications }) =>
      PushNotifications.addListener(
        "pushNotificationActionPerformed",
        ({ actionId, notification }) => {
          if (actionId === "tap") {
            onTap(notification.data?.path);
          }
        },
      ),
  );
  listening.catch((error: unknown) =>
    console.error("Could not listen for taps on notifications", error),
  );
  return () => {
    listening.then((handle) => handle.remove()).catch(() => {});
  };
}

/** Asks the phone where the app gets its pushes, as an address the WebAPI takes. */
async function register(platform: AppPlatform): Promise<string> {
  const { PushNotifications } = await import("@capacitor/push-notifications");
  const channel = nativePushChannel(platform);
  if (channel === PushChannel.FIREBASE) {
    await PushNotifications.createChannel(ANDROID_CHANNEL);
  }

  // The answer is an event, and on an iPhone one that nobody listens to is lost.
  let answered: (token: string) => void = () => {};
  let refused: (error: Error) => void = () => {};
  const token = new Promise<string>((resolve, reject) => {
    answered = resolve;
    refused = reject;
  });
  const listening = await Promise.all([
    PushNotifications.addListener("registration", ({ value }) =>
      answered(value),
    ),
    PushNotifications.addListener("registrationError", ({ error }) =>
      refused(new Error(error)),
    ),
  ]);
  const timer = setTimeout(
    () => refused(new Error("The phone did not answer")),
    TOKEN_TIMEOUT_MS,
  );
  try {
    const [, value] = await Promise.all([PushNotifications.register(), token]);
    return `${channel} ${value}`;
  } finally {
    clearTimeout(timer);
    await Promise.all(listening.map((handle) => handle.remove()));
  }
}
