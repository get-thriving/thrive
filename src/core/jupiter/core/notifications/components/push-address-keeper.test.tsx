import { JupiterNotificationsBackend } from "@jupiter/webapi-client";
import { waitFor } from "@testing-library/react";
import { type ReactNode, useContext } from "react";
import { afterEach, describe, expect, it, vi } from "vitest";

import { GlobalPropertiesContext } from "#/core/config-client";
import { PushAddressKeeper } from "#/core/notifications/components/push-address-keeper";
import { pushAddressMark } from "#/core/notifications/push-address-mark";
import {
  PUSH_ADDRESS,
  stubBrowserPush,
} from "#/core/notifications/testing/browser-push";
import { renderWithProviders } from "#/core/testing/render";
import { recordPosts } from "#/core/testing/route-page";

afterEach(() => {
  vi.unstubAllGlobals();
});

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

function open(lastMark?: string, backend = JupiterNotificationsBackend.PUSH) {
  const posts = recordPosts();
  const rendered = renderWithProviders(
    <WithBackend backend={backend}>
      <PushAddressKeeper userRefId="7" lastMark={lastMark} />
    </WithBackend>,
    {
      routes: [
        {
          path: "/app/workspace/core/notifications/this-device",
          action: posts.action,
        },
      ],
    },
  );
  return { posts, ...rendered };
}

// Long enough for the checks it does to be over.
const settle = () => new Promise((resolve) => setTimeout(resolve, 50));

describe("PushAddressKeeper", () => {
  it.each([
    ["was never told of", undefined],
    ["was told of for someone else", "another mark"],
  ])("tells of an address the WebAPI %s", async (_what, lastMark) => {
    stubBrowserPush({ permission: "granted", subscribed: true });
    const { posts } = open(lastMark);

    await expect
      .poll(() => posts.all)
      .toEqual([
        {
          intent: "reconnect",
          pushAddress: PUSH_ADDRESS,
          mark: await pushAddressMark("7", PUSH_ADDRESS),
        },
      ]);
  });

  it("is quiet when nothing changed", async () => {
    const { serviceWorker } = stubBrowserPush({
      permission: "granted",
      subscribed: true,
    });
    const { posts } = open(await pushAddressMark("7", PUSH_ADDRESS));

    await waitFor(() =>
      expect(serviceWorker.getRegistration).toHaveBeenCalled(),
    );
    await settle();
    expect(posts.all).toHaveLength(0);
  });

  it("is quiet in a browser that gets none", async () => {
    stubBrowserPush();
    const { posts } = open();

    await settle();
    expect(posts.all).toHaveLength(0);
  });

  it("is quiet on an instance that sends none", async () => {
    const { serviceWorker } = stubBrowserPush({
      permission: "granted",
      subscribed: true,
    });
    const { posts } = open(undefined, JupiterNotificationsBackend.NOOP);

    await settle();
    expect(serviceWorker.getRegistration).not.toHaveBeenCalled();
    expect(posts.all).toHaveLength(0);
  });

  it("says nothing once the page is gone", async () => {
    stubBrowserPush({ permission: "granted", subscribed: true });
    const { posts, unmount } = open();

    unmount();

    await settle();
    expect(posts.all).toHaveLength(0);
  });

  it("logs what the browser throws, and leaves the page alone", async () => {
    const { serviceWorker } = stubBrowserPush({ permission: "granted" });
    serviceWorker.getRegistration.mockRejectedValue(new Error("No"));
    const logged = vi.spyOn(console, "error").mockImplementation(() => {});
    open();

    await waitFor(() => expect(logged).toHaveBeenCalled());
  });
});
