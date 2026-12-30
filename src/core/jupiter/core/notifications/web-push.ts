import { AppShell } from "@jupiter/webapi-client";

import type { FrontDoorInfo } from "#/core/frontdoor";

const SERVICE_WORKER_PATH = "/service-worker.js";

/** Whether this browser can get our pushes, and if not, why (ADR 0032). */
export enum WebPushSupport {
  READY = "ready",
  // The person said no, which only they can take back, in the browser.
  BLOCKED = "blocked",
  // An iPhone or an iPad only gives a page pushes once it is on the Home Screen.
  NEEDS_HOME_SCREEN = "needs-home-screen",
  // One of our apps, whose web view has none.
  IN_AN_APP = "in-an-app",
  NONE = "none",
}

/** Asks the browser, so it is only for once the page runs in one. */
export function webPushSupport(
  frontDoor: Pick<FrontDoorInfo, "appShell">,
): WebPushSupport {
  if (!isInBrowser(frontDoor)) {
    return WebPushSupport.IN_AN_APP;
  }
  if (
    !("serviceWorker" in navigator) ||
    !("PushManager" in window) ||
    !("Notification" in window)
  ) {
    return isAppleTouchDevice()
      ? WebPushSupport.NEEDS_HOME_SCREEN
      : WebPushSupport.NONE;
  }
  return Notification.permission === "denied"
    ? WebPushSupport.BLOCKED
    : WebPushSupport.READY;
}

function isInBrowser(frontDoor: Pick<FrontDoorInfo, "appShell">): boolean {
  return (
    frontDoor.appShell === AppShell.BROWSER ||
    frontDoor.appShell === AppShell.PWA
  );
}

function isAppleTouchDevice(): boolean {
  // An iPad says it is a Mac, but no Mac has a touch screen.
  return (
    /iPhone|iPad/.test(navigator.userAgent) ||
    (/Macintosh/.test(navigator.userAgent) && navigator.maxTouchPoints > 1)
  );
}

export type WebPushSubscribed =
  | { outcome: "subscribed"; pushAddress: string }
  // They closed the browser's question with no answer, or answered no.
  | { outcome: "not-allowed" }
  | { outcome: "failed" };

/**
 * Asks the person to allow notifications, if they have not yet, and has the
 * browser take our pushes. It has to come from a click, or browsers don't ask.
 */
export async function subscribeToWebPush(
  publicKey: string,
): Promise<WebPushSubscribed> {
  try {
    if ((await Notification.requestPermission()) !== "granted") {
      return { outcome: "not-allowed" };
    }
    await navigator.serviceWorker.register(SERVICE_WORKER_PATH);
    const { pushManager } = await navigator.serviceWorker.ready;
    // One from before may be dead at the push service, or for another key.
    await (await pushManager.getSubscription())?.unsubscribe();
    const subscription = await pushManager.subscribe({
      userVisibleOnly: true,
      applicationServerKey: fromBase64Url(publicKey),
    });
    return { outcome: "subscribed", pushAddress: pushAddressOf(subscription) };
  } catch (error) {
    console.error("Could not subscribe to web push", error);
    return { outcome: "failed" };
  }
}

/** Where this browser gets our pushes now, if it does. It asks nothing. */
export async function currentWebPushAddress(
  frontDoor: Pick<FrontDoorInfo, "appShell">,
): Promise<string | undefined> {
  if (
    webPushSupport(frontDoor) !== WebPushSupport.READY ||
    Notification.permission !== "granted"
  ) {
    return undefined;
  }
  const registration = await navigator.serviceWorker.getRegistration();
  const subscription = await registration?.pushManager.getSubscription();
  return subscription ? pushAddressOf(subscription) : undefined;
}

/** The address as the WebAPI takes it: how to reach it, and what the browser gave. */
function pushAddressOf(subscription: PushSubscription): string {
  return `web-push ${JSON.stringify(subscription.toJSON())}`;
}

function fromBase64Url(text: string): Uint8Array<ArrayBuffer> {
  const binary = atob(text.replace(/-/g, "+").replace(/_/g, "/"));
  return Uint8Array.from(binary, (char) => char.charCodeAt(0));
}
