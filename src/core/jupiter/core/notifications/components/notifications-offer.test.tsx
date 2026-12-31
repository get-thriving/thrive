import { JupiterNotificationsBackend } from "@jupiter/webapi-client";
import { screen, waitFor } from "@testing-library/react";
import { type ReactNode, useContext } from "react";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";

import { GlobalPropertiesContext } from "#/core/config-client";
import type { ScoreAction } from "#/core/gamification/scores";
import { aStreak, aStreakOverview } from "#/core/gamification/testing/streak";
import { NotificationsOffer } from "#/core/notifications/components/notifications-offer";
import type { PushOffering } from "#/core/notifications/push-offering";
import { stubBrowserPush } from "#/core/notifications/testing/browser-push";
import { anOffering } from "#/core/notifications/testing/phone-push";
import { renderWithProviders } from "#/core/testing/render";
import { recordPosts } from "#/core/testing/route-page";

beforeEach(() => {
  window.localStorage.clear();
});

afterEach(() => {
  vi.unstubAllGlobals();
});

function did(options: { taskDays?: number; habit?: boolean }): ScoreAction {
  return {
    score: null,
    streak: {
      has_new_any_task_day: options.taskDays !== undefined,
      has_new_any_habit_day: options.habit ?? false,
      streak_overview: aStreakOverview({
        any_task: aStreak(options.taskDays ?? 9),
      }),
    },
  };
}

const A_HABIT = did({ habit: true });

function WithBackend(props: {
  backend: JupiterNotificationsBackend;
  children: ReactNode;
}) {
  const defaults = useContext(GlobalPropertiesContext);
  return (
    <GlobalPropertiesContext.Provider
      value={{ ...defaults, notificationsBackend: props.backend }}
    >
      {props.children}
    </GlobalPropertiesContext.Provider>
  );
}

function show(
  scoreAction: ScoreAction | undefined,
  options: {
    canBeOffered?: boolean;
    offering?: PushOffering | null;
    backend?: JupiterNotificationsBackend;
  } = {},
) {
  const posts = recordPosts();
  const { canBeOffered = true, offering = anOffering() } = options;
  const loader = vi.fn(() => ({ canBeOffered, offering }));
  const rendered = renderWithProviders(
    <WithBackend backend={options.backend ?? JupiterNotificationsBackend.PUSH}>
      <NotificationsOffer scoreAction={scoreAction} />
    </WithBackend>,
    {
      routes: [
        {
          path: "/app/workspace/core/notifications/this-device",
          loader,
          action: posts.action,
        },
      ],
    },
  );
  return { posts, loader, ...rendered };
}

const offer = () => screen.queryByRole("region", { name: "Get notifications" });
const settle = () => new Promise((resolve) => setTimeout(resolve, 50));

describe("NotificationsOffer", () => {
  it.each([
    ["the first habit of a day", A_HABIT],
    ["the third day of a streak", did({ taskDays: 3 })],
    ["a later day of one", did({ taskDays: 20 })],
  ])("comes after %s", async (_what, scoreAction) => {
    stubBrowserPush();
    show(scoreAction);

    await waitFor(() => expect(offer()).toBeTruthy());
  });

  it.each([
    ["nothing", undefined],
    ["the second day of a streak", did({ taskDays: 2 })],
    ["another task of the day", did({})],
    ["what is no streak", { score: null, streak: null }],
  ])("does not come after %s", async (_what, scoreAction) => {
    stubBrowserPush();
    const { loader } = show(scoreAction);

    await settle();
    expect(loader).not.toHaveBeenCalled();
    expect(offer()).toBeNull();
  });

  it("does not come where they would be blocked", async () => {
    stubBrowserPush({ permission: "denied" });
    const { loader } = show(A_HABIT);

    await waitFor(() => expect(loader).toHaveBeenCalled());
    await settle();
    expect(offer()).toBeNull();
  });

  it("does not come when the browser can't say", async () => {
    stubBrowserPush();
    vi.stubGlobal("Notification", {
      get permission() {
        throw new Error("No");
      },
    });
    const logged = vi.spyOn(console, "error").mockImplementation(() => {});
    show(A_HABIT);

    await waitFor(() => expect(logged).toHaveBeenCalled());
    expect(offer()).toBeNull();
  });

  it("does not come on an instance that sends none", async () => {
    stubBrowserPush();
    const { loader } = show(A_HABIT, {
      backend: JupiterNotificationsBackend.NOOP,
    });

    await settle();
    expect(loader).not.toHaveBeenCalled();
  });

  it.each([
    ["the device had them before", { canBeOffered: false }],
    ["there is no way to push", { offering: null }],
  ])("does not come when %s", async (_what, options) => {
    stubBrowserPush();
    const { loader } = show(A_HABIT, options);

    await waitFor(() => expect(loader).toHaveBeenCalled());
    await settle();
    expect(offer()).toBeNull();
  });

  it("turns them on, and goes", async () => {
    stubBrowserPush();
    const { posts, user } = show(A_HABIT);

    await user.click(
      await screen.findByRole("button", { name: "Turn on notifications" }),
    );

    await waitFor(() => expect(offer()).toBeNull());
    expect(posts.last()).toMatchObject({ intent: "turn-on" });
  });

  it("takes a no for good", async () => {
    stubBrowserPush();
    const first = show(A_HABIT);
    await first.user.click(
      await screen.findByRole("button", { name: "Not now" }),
    );
    expect(offer()).toBeNull();
    first.unmount();

    const second = show(A_HABIT);

    await settle();
    expect(second.loader).not.toHaveBeenCalled();
  });

  it("takes a no for the visit where nothing can be stored", async () => {
    stubBrowserPush();
    vi.stubGlobal("localStorage", {
      getItem: () => {
        throw new Error("No storage");
      },
      setItem: () => {
        throw new Error("No storage");
      },
    });
    const { user } = show(A_HABIT);

    await user.click(await screen.findByRole("button", { name: "Not now" }));

    expect(offer()).toBeNull();
  });
});
