import {
  AppPlatform,
  AppShell,
  type DeviceNotifications as DeviceNotificationsData,
  PushAnswer,
  PushChannel,
} from "@jupiter/webapi-client";
import { screen, waitFor } from "@testing-library/react";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";

import { DeviceNotifications } from "#/core/notifications/components/device-notifications";
import {
  PUSH_ADDRESS,
  stubBrowserPush,
} from "#/core/notifications/testing/browser-push";
import { aNotifiedDevice } from "#/core/notifications/testing/notifications";
import { anOffering } from "#/core/notifications/testing/phone-push";
import { renderWithProviders } from "#/core/testing/render";
import { recordPosts } from "#/core/testing/route-page";

const PATH = "/app/workspace/account/devices/1";

beforeEach(() => {
  stubBrowserPush();
});

afterEach(() => {
  vi.unstubAllGlobals();
});

function show(
  options: {
    notifications?: DeviceNotificationsData;
    isCurrent?: boolean;
    appShell?: AppShell;
    appPlatform?: AppPlatform;
    channels?: PushChannel[];
    answer?: unknown;
  } = {},
) {
  const posts = recordPosts(options.answer);
  const thisDevice = recordPosts();
  const rendered = renderWithProviders(
    <DeviceNotifications
      device={{
        app_shell: options.appShell ?? AppShell.BROWSER,
        app_platform: options.appPlatform ?? AppPlatform.DESKTOP_LINUX,
      }}
      action={PATH}
      notifications={options.notifications}
      isCurrent={options.isCurrent ?? false}
      offering={anOffering({
        channels: options.channels ?? Object.values(PushChannel),
      })}
      inputsEnabled
    />,
    {
      path: PATH,
      action: posts.action,
      routes: [
        {
          path: "/app/workspace/core/notifications/this-device",
          action: thisDevice.action,
        },
      ],
    },
  );
  return { posts, thisDevice, ...rendered };
}

const isOn = () =>
  screen.getByRole("switch", { name: "Notifications on this device" });
const sendTest = () => screen.queryByRole("button", { name: "Send a test" });

describe("a device's notifications", () => {
  it("are turned on from the device itself, which says where to send them", async () => {
    const { posts, thisDevice, user } = show({ isCurrent: true });
    expect(isOn()).not.toBeChecked();
    expect(sendTest()).toBeNull();
    await waitFor(() => expect(isOn()).toBeEnabled());

    await user.click(isOn());

    await expect
      .poll(() => thisDevice.last())
      .toMatchObject({ intent: "turn-on", pushAddress: PUSH_ADDRESS });
    expect(posts.all).toHaveLength(0);
  });

  it("stay off when the browser is told not to", async () => {
    stubBrowserPush({ answer: "denied" });
    const { user } = show({ isCurrent: true });
    await waitFor(() => expect(isOn()).toBeEnabled());

    await user.click(isOn());

    expect(await screen.findByText(/was not allowed/u)).toBeTruthy();
    expect(await screen.findByText(/are blocked/u)).toBeTruthy();
    expect(isOn()).not.toBeChecked();
    expect(isOn()).toBeDisabled();
  });

  it("are off on this device while nothing can reach it", () => {
    show({
      isCurrent: true,
      notifications: aNotifiedDevice({ is_connected: false }),
    });

    expect(isOn()).not.toBeChecked();
  });

  it.each([true, false])(
    "are switched off as a row, being this device or not: %s",
    async (isCurrent) => {
      const { posts, user } = show({
        isCurrent,
        notifications: aNotifiedDevice(),
      });
      expect(isOn()).toBeChecked();

      await user.click(isOn());

      await expect
        .poll(() => posts.last())
        .toEqual({ intent: "row", row: "notifications", isOn: "false" });
      expect(isOn()).not.toBeChecked();
    },
  );

  it("are switched on again from another device", async () => {
    const { posts, user } = show({
      notifications: aNotifiedDevice({ is_on: false }),
    });
    expect(sendTest()).toBeNull();

    await user.click(isOn());

    await expect.poll(() => posts.last()?.isOn).toBe("true");
  });

  it.each([
    [AppShell.BROWSER, /open this page there/u],
    [AppShell.PWA, /open this page there/u],
    [AppShell.DESKTOP_ELECTRON, /The app can't show notifications yet/u],
  ])("can't be turned on from elsewhere first, for %s", (appShell, why) => {
    show({ appShell });

    expect(screen.getByText(why)).toBeTruthy();
    expect(isOn()).toBeDisabled();
  });

  it.each([
    [[PushChannel.FIREBASE], /open this page there/u],
    [[PushChannel.APPLE], /The app can't show notifications yet/u],
  ])("can be had by an Android phone where there are %s", (channels, says) => {
    show({
      appShell: AppShell.MOBILE_CAPACITOR,
      appPlatform: AppPlatform.MOBILE_ANDROID,
      channels,
    });

    expect(screen.getByText(says)).toBeTruthy();
  });

  it("say where to choose which ones", () => {
    show();

    expect(screen.getByRole("link", { name: "your account" })).toHaveAttribute(
      "href",
      "/app/workspace/account",
    );
  });

  it.each([
    [PushAnswer.SENT, /^Sent/u],
    [PushAnswer.TRY_AGAIN, /could not be sent/u],
  ])("can be tried, and say when a test is %s", async (answer, says) => {
    const { posts, user } = show({
      notifications: aNotifiedDevice(),
      answer: { theType: "no-error-some-data", data: { answer } },
    });

    await user.click(sendTest()!);

    expect(await screen.findByText(says)).toBeTruthy();
    expect(posts.all).toEqual([{ intent: "send-test" }]);
  });

  it("say why a test was refused", async () => {
    const { user } = show({
      notifications: aNotifiedDevice(),
      answer: {
        theType: "some-error-no-data",
        globalError: "They are off",
        fieldErrors: {},
      },
    });

    await user.click(sendTest()!);

    expect(await screen.findByText("They are off")).toBeTruthy();
  });

  it("say so when a test finds the device gone", async () => {
    let isConnected = true;
    const { user } = renderWithProviders(null, {
      path: PATH,
      // As the page does, it loads again after the test, and finds it gone.
      loader: () => isConnected,
      action: () => {
        isConnected = false;
        return {
          theType: "no-error-some-data",
          data: { answer: PushAnswer.DEVICE_GONE },
        };
      },
      wrapper: () => (
        <DeviceNotifications
          device={{
            app_shell: AppShell.BROWSER,
            app_platform: AppPlatform.DESKTOP_LINUX,
          }}
          offering={anOffering()}
          action={PATH}
          notifications={aNotifiedDevice({ is_connected: isConnected })}
          isCurrent={false}
          inputsEnabled
        />
      ),
    });

    await user.click(
      await screen.findByRole("button", { name: "Send a test" }),
    );

    expect(await screen.findByText(/no longer takes/u)).toBeTruthy();
    expect(screen.getByText(/gets none for now/u)).toBeTruthy();
    expect(sendTest()).toBeNull();
    // It is still on, for when it is back.
    expect(isOn()).toBeChecked();
  });
});
