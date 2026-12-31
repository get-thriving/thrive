import { screen } from "@testing-library/react";
import { beforeEach, describe, expect, it, vi } from "vitest";

import type { FrontDoorInfo } from "#/core/frontdoor";
import { FrontDoorInfoContext } from "#/core/infra/frontdoor-info-context";
import { PushTapOpener } from "#/core/notifications/components/push-tap-opener";
import {
  anApp,
  listening,
  PushNotifications,
  stubPhonePush,
  tapNotification,
} from "#/core/notifications/testing/phone-push";
import { renderWithProviders } from "#/core/testing/render";

vi.mock(
  "@capacitor/push-notifications",
  () => import("#/core/notifications/testing/phone-push"),
);

beforeEach(() => {
  stubPhonePush();
});

function open(frontDoor: FrontDoorInfo = anApp()) {
  return renderWithProviders(
    <FrontDoorInfoContext.Provider value={frontDoor}>
      <PushTapOpener />
    </FrontDoorInfoContext.Provider>,
    {
      path: "/app/start",
      routes: [
        { path: "/app/workspace", Component: () => "the home page" },
        { path: "/app/workspace/habits", Component: () => "the habits" },
      ],
    },
  );
}

describe("PushTapOpener", () => {
  it("goes to the page of a tapped notification", async () => {
    open();
    await vi.waitFor(() => expect(listening()).toBe(1));

    tapNotification({ path: "/app/workspace/habits?due=today" });

    expect(await screen.findByText("the habits")).toBeTruthy();
  });

  it.each([
    ["another site", "https://example.com/app/workspace/habits"],
    ["another site, with less to it", "//example.com/x"],
    ["no address at all", "http://"],
    ["nothing", undefined],
  ])("goes home for %s", async (_what, path) => {
    open();
    await vi.waitFor(() => expect(listening()).toBe(1));

    tapNotification({ path });

    expect(await screen.findByText("the home page")).toBeTruthy();
  });

  it("stays on the page if it is on it already", async () => {
    vi.stubGlobal("location", new URL("http://localhost/app/workspace/habits"));
    open();
    await vi.waitFor(() => expect(listening()).toBe(1));

    tapNotification({ path: "/app/workspace/habits" });

    await new Promise((resolve) => setTimeout(resolve, 20));
    expect(screen.queryByText("the habits")).toBeNull();
    vi.unstubAllGlobals();
  });

  it("stops with the page", async () => {
    const { unmount } = open();
    await vi.waitFor(() => expect(listening()).toBe(1));

    unmount();

    await vi.waitFor(() => expect(listening()).toBe(0));
  });

  it("does nothing outside of an app that gets pushes", async () => {
    open(anApp({ shellFeatures: [] }));

    expect(PushNotifications.addListener).not.toHaveBeenCalled();
  });
});
