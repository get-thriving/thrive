// The plugin of the mobile app that gets pushes from the phone (ADR 0027). A test
// puts it in the place of the real one, and says what the phone is like:
//
//   vi.mock("@capacitor/push-notifications", () =>
//     import("#/core/notifications/testing/phone-push"));
//   stubPhonePush({ permission: "granted" });
import type {
  ActionPerformed,
  PermissionStatus,
} from "@capacitor/push-notifications";
import {
  AppDistribution,
  AppPlatform,
  AppShell,
  PushChannel,
} from "@jupiter/webapi-client";
import { vi } from "vitest";

import { type FrontDoorInfo, ShellFeature } from "#/core/frontdoor";
import type { PushOffering } from "#/core/notifications/push-offering";

type Listener = (event: never) => void;

const listeners = new Map<string, Set<Listener>>();

export const PushNotifications = {
  checkPermissions: vi.fn(),
  requestPermissions: vi.fn(),
  createChannel: vi.fn(),
  register: vi.fn(),
  addListener: vi.fn(),
};

/** What the phone gives, as it writes it. */
export const A_DEVICE_TOKEN = "0A1B".repeat(16);

/** `permission` is what the person said before, and `answer` what they say if asked. */
export function stubPhonePush(
  options: {
    permission?: PermissionStatus["receive"];
    answer?: PermissionStatus["receive"];
    // What it says when asked for the token, or nothing at all.
    says?: "token" | "error" | "nothing";
  } = {},
) {
  let { permission = "prompt" } = options;
  const { answer = "granted", says = "token" } = options;
  listeners.clear();

  PushNotifications.checkPermissions.mockImplementation(async () => ({
    receive: permission,
  }));
  PushNotifications.requestPermissions.mockImplementation(async () => {
    permission = answer;
    return { receive: permission };
  });
  PushNotifications.createChannel.mockResolvedValue(undefined);
  PushNotifications.addListener.mockImplementation(
    async (event: string, listener: Listener) => {
      listeners.set(event, (listeners.get(event) ?? new Set()).add(listener));
      return {
        remove: async () => void listeners.get(event)?.delete(listener),
      };
    },
  );
  PushNotifications.register.mockImplementation(async () => {
    if (says === "token") {
      emit("registration", { value: A_DEVICE_TOKEN });
    } else if (says === "error") {
      emit("registrationError", { error: "No entitlement" });
    }
  });
}

/** Has the person tap a notification. */
export function tapNotification(data: unknown, actionId = "tap") {
  emit("pushNotificationActionPerformed", {
    actionId,
    notification: { id: "1", data },
  } satisfies ActionPerformed);
}

/** How many wait for what the phone says. */
export function listening(): number {
  return [...listeners.values()].reduce((sum, it) => sum + it.size, 0);
}

function emit(event: string, payload: unknown) {
  listeners.get(event)?.forEach((listener) => listener(payload as never));
}

/** The mobile app, on an iPhone unless told otherwise. */
export function anApp(overrides: Partial<FrontDoorInfo> = {}): FrontDoorInfo {
  return {
    clientVersion: "1.0.0",
    appShell: AppShell.MOBILE_CAPACITOR,
    appPlatform: AppPlatform.MOBILE_IOS,
    appDistribution: AppDistribution.APP_STORE,
    shellFeatures: [ShellFeature.PUSH_NOTIFICATIONS],
    ...overrides,
  };
}

/** An instance that can push to anything. */
export function anOffering(
  overrides: Partial<PushOffering> = {},
): PushOffering {
  return {
    channels: Object.values(PushChannel),
    publicKey: "-_-_",
    ...overrides,
  };
}
