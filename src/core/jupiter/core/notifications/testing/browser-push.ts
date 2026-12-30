// The parts of a browser that do web push, which the page of a test has none of
// (ADR 0027).
import { vi } from "vitest";

/** The address of what `stubBrowserPush` subscribes to. */
export const SUBSCRIPTION = {
  endpoint: "https://fcm.googleapis.com/fcm/send/abc",
  keys: { p256dh: "key", auth: "secret" },
};

export const PUSH_ADDRESS = `web-push ${JSON.stringify(SUBSCRIPTION)}`;

/** What a browser subscribes with: three bytes, that need both odd characters. */
export const PUBLIC_KEY = "-_-_";

/**
 * Gives the page a browser that does web push. `permission` is what the person
 * said before, and `answer` what they say when asked. Undone by
 * `vi.unstubAllGlobals()`.
 */
export function stubBrowserPush(
  options: {
    permission?: NotificationPermission;
    answer?: NotificationPermission;
    subscribed?: boolean;
  } = {},
) {
  const { permission = "default", answer = "granted" } = options;
  const unsubscribe = vi.fn(async () => true);
  const subscription = { toJSON: () => SUBSCRIPTION, unsubscribe };
  const pushManager = {
    getSubscription: vi.fn(async () =>
      options.subscribed ? subscription : null,
    ),
    subscribe: vi.fn(
      async (_options: PushSubscriptionOptionsInit) => subscription,
    ),
  };
  const notification = {
    permission,
    requestPermission: vi.fn(async () => {
      notification.permission = answer;
      return answer;
    }),
  };
  const serviceWorker = {
    register: vi.fn(async (_path: string) => ({ pushManager })),
    ready: Promise.resolve({ pushManager }),
    getRegistration: vi.fn(async () => ({ pushManager })),
  };
  vi.stubGlobal("Notification", notification);
  vi.stubGlobal("PushManager", class {});
  vi.stubGlobal("navigator", {
    userAgent: "Mozilla/5.0 (X11; Linux x86_64)",
    maxTouchPoints: 0,
    serviceWorker,
  });
  return { notification, pushManager, serviceWorker, unsubscribe };
}

/** Gives the page a browser with no web push. */
export function stubNoBrowserPush(userAgent: string, maxTouchPoints = 0) {
  vi.stubGlobal("navigator", { userAgent, maxTouchPoints });
}
