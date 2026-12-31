import type { PushSubscribed } from "#/core/notifications/push-subscribed";
import { PushSupport } from "#/core/notifications/push-support";

const SERVICE_WORKER_PATH = "/service-worker.js";

/** Asks the browser, so it is only for once the page runs in one. */
export function webPushSupport(): PushSupport {
  if (
    !("serviceWorker" in navigator) ||
    !("PushManager" in window) ||
    !("Notification" in window)
  ) {
    return isAppleTouchDevice()
      ? PushSupport.NEEDS_HOME_SCREEN
      : PushSupport.NONE;
  }
  return Notification.permission === "denied"
    ? PushSupport.BLOCKED
    : PushSupport.READY;
}

function isAppleTouchDevice(): boolean {
  // An iPad says it is a Mac, but no Mac has a touch screen.
  return (
    /iPhone|iPad/.test(navigator.userAgent) ||
    (/Macintosh/.test(navigator.userAgent) && navigator.maxTouchPoints > 1)
  );
}

/**
 * Asks the person to allow notifications, if they have not yet, and has the
 * browser take our pushes. It has to come from a click, or browsers don't ask.
 */
export async function subscribeToWebPush(
  publicKey: string,
): Promise<PushSubscribed> {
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
export async function currentWebPushAddress(): Promise<string | undefined> {
  if (
    webPushSupport() !== PushSupport.READY ||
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
