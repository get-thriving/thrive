import { AppShell } from "@jupiter/webapi-client";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";

import {
  currentPushAddress,
  pushSupport,
  subscribeToPush,
} from "#/core/notifications/push";
import { PushSupport } from "#/core/notifications/push-support";
import {
  PUSH_ADDRESS,
  stubBrowserPush,
} from "#/core/notifications/testing/browser-push";
import {
  A_DEVICE_TOKEN,
  anApp,
  anOffering,
  stubPhonePush,
} from "#/core/notifications/testing/phone-push";

vi.mock(
  "@capacitor/push-notifications",
  () => import("#/core/notifications/testing/phone-push"),
);

const A_BROWSER = anApp({ appShell: AppShell.BROWSER });
const THE_DESKTOP_APP = anApp({ appShell: AppShell.DESKTOP_ELECTRON });

beforeEach(() => {
  window.localStorage.clear();
  // The web view of an app may say it has it too.
  stubBrowserPush({ permission: "granted", subscribed: true });
  stubPhonePush();
});

afterEach(() => {
  vi.unstubAllGlobals();
});

describe("getting pushes", () => {
  it.each([AppShell.BROWSER, AppShell.PWA])("in %s is up to it", async (at) => {
    const frontDoor = anApp({ appShell: at });

    expect(await pushSupport(frontDoor, anOffering())).toBe(PushSupport.READY);
    expect(await subscribeToPush(frontDoor, anOffering())).toEqual({
      outcome: "subscribed",
      pushAddress: PUSH_ADDRESS,
    });
    expect(await currentPushAddress(frontDoor)).toBe(PUSH_ADDRESS);
  });

  it("in a browser takes a key to subscribe with", async () => {
    expect(await pushSupport(A_BROWSER, anOffering({ publicKey: null }))).toBe(
      PushSupport.NONE,
    );
  });

  it("in the mobile app is up to the phone", async () => {
    const pushAddress = `apple ${A_DEVICE_TOKEN}`;

    expect(await pushSupport(anApp(), anOffering())).toBe(PushSupport.READY);
    expect(await subscribeToPush(anApp(), anOffering())).toEqual({
      outcome: "subscribed",
      pushAddress,
    });
    expect(await currentPushAddress(anApp())).toBe(pushAddress);
  });

  it("is not there in the desktop app", async () => {
    expect(await pushSupport(THE_DESKTOP_APP, anOffering())).toBe(
      PushSupport.NOT_IN_APP,
    );
    expect(await currentPushAddress(THE_DESKTOP_APP)).toBeUndefined();
  });
});
