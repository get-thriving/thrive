import {
  AppShell,
  type DeviceNotifications as DeviceNotificationsData,
  NotificationKind,
  PushAnswer,
  WorkspaceFeature,
} from "@jupiter/webapi-client";
import { screen } from "@testing-library/react";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";

import { DeviceNotifications } from "#/core/notifications/components/device-notifications";
import { stubBrowserPush } from "#/core/notifications/testing/browser-push";
import { aNotifiedDevice } from "#/core/notifications/testing/notifications";
import { renderWithProviders } from "#/core/testing/render";
import { recordPosts } from "#/core/testing/route-page";
import { aWorkspace } from "#/core/workspaces/testing/workspace";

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
    answer?: unknown;
    withoutHabits?: boolean;
  } = {},
) {
  const posts = recordPosts(options.answer);
  const workspace = aWorkspace();
  const rendered = renderWithProviders(
    <DeviceNotifications
      device={{ app_shell: options.appShell ?? AppShell.BROWSER }}
      action={PATH}
      notifications={options.notifications}
      isCurrent={options.isCurrent ?? false}
      publicKey="key"
      inputsEnabled
    />,
    {
      path: PATH,
      action: posts.action,
      topLevelInfo: options.withoutHabits
        ? {
            workspace: {
              ...workspace,
              feature_flags: {
                ...workspace.feature_flags,
                [WorkspaceFeature.HABITS]: false,
              },
            },
          }
        : undefined,
    },
  );
  return { posts, ...rendered };
}

const habits = () =>
  screen.queryByRole("switch", { name: "Habits of the day" });
const streak = () => screen.queryByRole("switch", { name: "Streak last call" });
const turnOn = () =>
  screen.queryByRole("button", { name: "Turn on notifications" });
const sendTest = () => screen.queryByRole("button", { name: "Send a test" });

describe("a device's notifications", () => {
  it("can be turned on from the device itself", () => {
    show({ isCurrent: true });

    expect(turnOn()).toBeTruthy();
    expect(habits()).toBeNull();
    expect(sendTest()).toBeNull();
  });

  it.each([
    [AppShell.BROWSER, /open this page on it/u],
    [AppShell.PWA, /open this page on it/u],
    [AppShell.MOBILE_CAPACITOR, /The app can't show notifications yet/u],
  ])("can't be turned on from elsewhere, for %s", (appShell, why) => {
    show({ appShell });

    expect(screen.getByText(why)).toBeTruthy();
    expect(turnOn()).toBeNull();
  });

  it("are chosen one by one", async () => {
    const { posts, user } = show({
      notifications: aNotifiedDevice({
        kinds: [NotificationKind.HABITS_OF_THE_DAY],
      }),
    });
    expect(habits()).toBeChecked();
    expect(streak()).not.toBeChecked();

    await user.click(streak()!);
    await expect
      .poll(() => posts.last())
      .toEqual({
        intent: "row",
        row: "notifications",
        kinds: "habits-of-the-day,streak-last-call",
      });

    await user.click(habits()!);
    await expect.poll(() => posts.last()?.kinds).toBe("streak-last-call");
    await user.click(streak()!);
    await expect.poll(() => posts.last()?.kinds).toBe("");
  });

  it("keep the choice about a feature that is off", async () => {
    const { posts, user } = show({
      notifications: aNotifiedDevice(),
      withoutHabits: true,
    });
    expect(habits()).toBeNull();

    await user.click(streak()!);

    await expect.poll(() => posts.last()?.kinds).toBe("habits-of-the-day");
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
          device={{ app_shell: AppShell.BROWSER }}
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
    // What was chosen for it is still there to change.
    expect(habits()).toBeChecked();
  });
});
