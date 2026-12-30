import { AppPlatform, PushChannel } from "@jupiter/webapi-client";
import { beforeEach, describe, expect, it, vi } from "vitest";

import {
  currentNativePushAddress,
  nativePushChannel,
  nativePushSupport,
  onNativePushTap,
  subscribeToNativePush,
} from "#/core/notifications/native-push";
import { PushSupport } from "#/core/notifications/push-support";
import {
  A_DEVICE_TOKEN,
  anApp,
  listening,
  PushNotifications,
  stubPhonePush,
  tapNotification,
} from "#/core/notifications/testing/phone-push";

vi.mock(
  "@capacitor/push-notifications",
  () => import("#/core/notifications/testing/phone-push"),
);

const AN_ANDROID = anApp({ appPlatform: AppPlatform.MOBILE_ANDROID });
const ALL = Object.values(PushChannel);

beforeEach(() => {
  window.localStorage.clear();
});

describe("nativePushChannel", () => {
  it.each([
    [AppPlatform.MOBILE_IOS, PushChannel.APPLE],
    [AppPlatform.TABLET_IOS, PushChannel.APPLE],
    [AppPlatform.MOBILE_ANDROID, PushChannel.FIREBASE],
    [AppPlatform.TABLET_ANDROID, PushChannel.FIREBASE],
    [AppPlatform.DESKTOP_MACOS, undefined],
  ])("on %s is %s", (platform, channel) => {
    expect(nativePushChannel(platform)).toBe(channel);
  });
});

describe("nativePushSupport", () => {
  it.each(["granted", "prompt", "prompt-with-rationale"] as const)(
    "is ready when the permission is %s",
    async (permission) => {
      stubPhonePush({ permission });

      expect(await nativePushSupport(anApp(), ALL)).toBe(PushSupport.READY);
    },
  );

  it("is blocked once the person said no", async () => {
    stubPhonePush({ permission: "denied" });

    expect(await nativePushSupport(anApp(), ALL)).toBe(
      PushSupport.BLOCKED_IN_APP,
    );
  });

  it("wants a newer app when this one has no such feature", async () => {
    expect(await nativePushSupport(anApp({ shellFeatures: [] }), ALL)).toBe(
      PushSupport.OUTDATED_APP,
    );
  });

  it("is not there when the instance has no keys for the phone", async () => {
    // Nor is a newer app any help then.
    expect(
      await nativePushSupport(anApp({ shellFeatures: [] }), [
        PushChannel.WEB_PUSH,
        PushChannel.FIREBASE,
      ]),
    ).toBe(PushSupport.NOT_IN_APP);
  });
});

describe("subscribeToNativePush", () => {
  it("gives the address of an iPhone", async () => {
    stubPhonePush();

    expect(await subscribeToNativePush(anApp())).toEqual({
      outcome: "subscribed",
      pushAddress: `apple ${A_DEVICE_TOKEN}`,
    });
    expect(PushNotifications.createChannel).not.toHaveBeenCalled();
    expect(listening()).toBe(0);
  });

  it("gives the address of an Android phone, which shows them as nudges", async () => {
    stubPhonePush();

    expect(await subscribeToNativePush(AN_ANDROID)).toEqual({
      outcome: "subscribed",
      pushAddress: `firebase ${A_DEVICE_TOKEN}`,
    });
    expect(PushNotifications.createChannel).toHaveBeenCalledWith(
      expect.objectContaining({ id: "nudges" }),
    );
  });

  it("registers nothing when the answer is no", async () => {
    stubPhonePush({ answer: "denied" });

    expect(await subscribeToNativePush(anApp())).toEqual({
      outcome: "not-allowed",
    });
    expect(PushNotifications.register).not.toHaveBeenCalled();
  });

  it("fails with the phone, and logs why", async () => {
    stubPhonePush({ says: "error" });
    const logged = vi.spyOn(console, "error").mockImplementation(() => {});

    expect(await subscribeToNativePush(anApp())).toEqual({ outcome: "failed" });
    expect(logged).toHaveBeenCalledWith(
      expect.anything(),
      new Error("No entitlement"),
    );
    expect(listening()).toBe(0);
  });

  it("does not wait for a phone that never answers", async () => {
    vi.useFakeTimers({ shouldAdvanceTime: true });
    vi.spyOn(console, "error").mockImplementation(() => {});
    stubPhonePush({ says: "nothing" });

    const subscribed = subscribeToNativePush(anApp());
    await vi.waitFor(() =>
      expect(PushNotifications.register).toHaveBeenCalled(),
    );
    await vi.advanceTimersByTimeAsync(20_000);

    expect(await subscribed).toEqual({ outcome: "failed" });
    vi.useRealTimers();
  });
});

describe("currentNativePushAddress", () => {
  it("is where the app gets its pushes, once they were turned on", async () => {
    stubPhonePush();
    await subscribeToNativePush(anApp());

    expect(await currentNativePushAddress(anApp())).toBe(
      `apple ${A_DEVICE_TOKEN}`,
    );
  });

  it("is none before that, even if the phone allows them", async () => {
    stubPhonePush({ permission: "granted" });

    expect(await currentNativePushAddress(AN_ANDROID)).toBeUndefined();
    expect(PushNotifications.register).not.toHaveBeenCalled();
  });

  it("is none once they were turned off in the phone's settings", async () => {
    stubPhonePush();
    await subscribeToNativePush(anApp());
    stubPhonePush({ permission: "denied" });

    expect(await currentNativePushAddress(anApp())).toBeUndefined();
  });

  it("is none in an app that has no such feature", async () => {
    stubPhonePush();
    await subscribeToNativePush(anApp());

    expect(
      await currentNativePushAddress(anApp({ shellFeatures: [] })),
    ).toBeUndefined();
  });
});

describe("onNativePushTap", () => {
  it("tells of what a tapped one opens, until it is stopped", async () => {
    stubPhonePush();
    const onTap = vi.fn();
    const stop = onNativePushTap(onTap);
    await vi.waitFor(() => expect(listening()).toBe(1));

    tapNotification({ path: "/app/workspace/habits" });
    tapNotification({ path: "/elsewhere" }, "dismiss");
    tapNotification(undefined);

    expect(onTap.mock.calls).toEqual([["/app/workspace/habits"], [undefined]]);
    stop();
    await vi.waitFor(() => expect(listening()).toBe(0));
  });

  it("logs when it can't listen, and stops quietly", async () => {
    stubPhonePush();
    PushNotifications.addListener.mockRejectedValue(new Error("No plugin"));
    const logged = vi.spyOn(console, "error").mockImplementation(() => {});

    const stop = onNativePushTap(vi.fn());

    await vi.waitFor(() => expect(logged).toHaveBeenCalled());
    stop();
  });
});
