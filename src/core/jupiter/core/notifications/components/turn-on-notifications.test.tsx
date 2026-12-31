import { screen, waitFor } from "@testing-library/react";
import { afterEach, describe, expect, it, vi } from "vitest";

import { TurnOnNotifications } from "#/core/notifications/components/turn-on-notifications";
import {
  stubBrowserPush,
  stubNoBrowserPush,
} from "#/core/notifications/testing/browser-push";
import { anOffering } from "#/core/notifications/testing/phone-push";
import { renderWithProviders } from "#/core/testing/render";
import { recordPosts } from "#/core/testing/route-page";

afterEach(() => {
  vi.unstubAllGlobals();
});

const OFFERING = anOffering();

function show() {
  const posts = recordPosts();
  const onTurnedOn = vi.fn();
  const rendered = renderWithProviders(
    <TurnOnNotifications offering={OFFERING} onTurnedOn={onTurnedOn} />,
    {
      routes: [
        {
          path: "/app/workspace/core/notifications/this-device",
          action: posts.action,
        },
      ],
    },
  );
  return { posts, onTurnedOn, ...rendered };
}

describe("TurnOnNotifications", () => {
  it("turns them on with a click", async () => {
    stubBrowserPush();
    const { posts, onTurnedOn, user } = show();

    await user.click(
      await screen.findByRole("button", { name: "Turn on notifications" }),
    );

    await waitFor(() => expect(onTurnedOn).toHaveBeenCalled());
    expect(posts.last()).toMatchObject({ intent: "turn-on" });
  });

  it("says what went wrong, and can be tried again", async () => {
    stubBrowserPush({ answer: "default" });
    const { user } = show();

    await user.click(await screen.findByRole("button"));

    expect(await screen.findByText(/was not allowed/u)).toBeTruthy();
    expect(screen.getByRole("button")).toBeEnabled();
  });

  it("offers no button that can't work", async () => {
    stubNoBrowserPush("Old");
    show();

    expect(await screen.findByText(/This browser can't/u)).toBeTruthy();
    expect(screen.queryByRole("button")).toBeNull();
  });
});
