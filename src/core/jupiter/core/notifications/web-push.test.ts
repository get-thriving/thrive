import { AppShell } from "@jupiter/webapi-client";
import { afterEach, describe, expect, it, vi } from "vitest";

import {
  PUBLIC_KEY,
  PUSH_ADDRESS,
  stubBrowserPush,
  stubNoBrowserPush,
} from "#/core/notifications/testing/browser-push";
import {
  currentWebPushAddress,
  subscribeToWebPush,
  WebPushSupport,
  webPushSupport,
} from "#/core/notifications/web-push";

const BROWSER = { appShell: AppShell.BROWSER };
const IPHONE = "Mozilla/5.0 (iPhone; CPU iPhone OS 18_0 like Mac OS X)";
const MAC = "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7)";

afterEach(() => {
  vi.unstubAllGlobals();
});

describe("webPushSupport", () => {
  it.each([AppShell.BROWSER, AppShell.PWA])("is ready in %s", (appShell) => {
    stubBrowserPush();

    expect(webPushSupport({ appShell })).toBe(WebPushSupport.READY);
  });

  it.each([AppShell.DESKTOP_ELECTRON, AppShell.MOBILE_CAPACITOR])(
    "is not there in %s, whatever its web view says",
    (appShell) => {
      stubBrowserPush();

      expect(webPushSupport({ appShell })).toBe(WebPushSupport.IN_AN_APP);
    },
  );

  it("is blocked once the person said no", () => {
    stubBrowserPush({ permission: "denied" });

    expect(webPushSupport(BROWSER)).toBe(WebPushSupport.BLOCKED);
  });

  it.each([
    ["an iPhone", IPHONE, 5, WebPushSupport.NEEDS_HOME_SCREEN],
    [
      "an iPad, which says it is a Mac",
      MAC,
      5,
      WebPushSupport.NEEDS_HOME_SCREEN,
    ],
    ["an old Mac", MAC, 0, WebPushSupport.NONE],
    ["another old browser", "Mozilla/4.0", 0, WebPushSupport.NONE],
  ])("says what is missing on %s", (_what, userAgent, touches, support) => {
    stubNoBrowserPush(userAgent, touches);

    expect(webPushSupport(BROWSER)).toBe(support);
  });
});

describe("subscribeToWebPush", () => {
  it("gives the address to push to", async () => {
    const { pushManager, serviceWorker } = stubBrowserPush();

    expect(await subscribeToWebPush(PUBLIC_KEY)).toEqual({
      outcome: "subscribed",
      pushAddress: PUSH_ADDRESS,
    });
    expect(serviceWorker.register).toHaveBeenCalledWith("/service-worker.js");
    expect(pushManager.subscribe).toHaveBeenCalledWith({
      userVisibleOnly: true,
      applicationServerKey: Uint8Array.from([0xfb, 0xff, 0xbf]),
    });
  });

  it("drops a subscription from before, which may be dead", async () => {
    const { pushManager, unsubscribe } = stubBrowserPush({ subscribed: true });

    await subscribeToWebPush(PUBLIC_KEY);

    expect(unsubscribe).toHaveBeenCalled();
    expect(pushManager.subscribe).toHaveBeenCalled();
  });

  it.each(["denied", "default"] as const)(
    "registers nothing when the answer is %s",
    async (answer) => {
      const { serviceWorker } = stubBrowserPush({ answer });

      expect(await subscribeToWebPush(PUBLIC_KEY)).toEqual({
        outcome: "not-allowed",
      });
      expect(serviceWorker.register).not.toHaveBeenCalled();
    },
  );

  it("fails with the browser, and logs why", async () => {
    const { pushManager } = stubBrowserPush();
    pushManager.subscribe.mockRejectedValue(new Error("No push service"));
    const logged = vi.spyOn(console, "error").mockImplementation(() => {});

    expect(await subscribeToWebPush(PUBLIC_KEY)).toEqual({ outcome: "failed" });
    expect(logged).toHaveBeenCalled();
  });
});

describe("currentWebPushAddress", () => {
  it("is where the browser gets its pushes", async () => {
    stubBrowserPush({ permission: "granted", subscribed: true });

    expect(await currentWebPushAddress(BROWSER)).toBe(PUSH_ADDRESS);
  });

  it("is none before it subscribed", async () => {
    stubBrowserPush({ permission: "granted" });

    expect(await currentWebPushAddress(BROWSER)).toBeUndefined();
  });

  it("is none with no service worker", async () => {
    const { serviceWorker } = stubBrowserPush({ permission: "granted" });
    serviceWorker.getRegistration.mockResolvedValue(undefined as never);

    expect(await currentWebPushAddress(BROWSER)).toBeUndefined();
  });

  it("asks nothing of someone who has not allowed it", async () => {
    const { notification } = stubBrowserPush({ subscribed: true });

    expect(await currentWebPushAddress(BROWSER)).toBeUndefined();
    expect(notification.requestPermission).not.toHaveBeenCalled();
  });

  it("is none where there is no web push", async () => {
    stubNoBrowserPush(IPHONE);

    expect(await currentWebPushAddress(BROWSER)).toBeUndefined();
  });
});
