import { act, screen } from "@testing-library/react";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";

import { NotificationOpener } from "#/core/notifications/components/notification-opener";
import { renderWithProviders } from "#/core/testing/render";

const HABITS = "/app/workspace/habits";

let serviceWorker: EventTarget;

beforeEach(() => {
  serviceWorker = new EventTarget();
  vi.stubGlobal("navigator", { serviceWorker });
});

afterEach(() => {
  vi.unstubAllGlobals();
});

function open() {
  return renderWithProviders(<NotificationOpener />, {
    path: "/app/start",
    routes: [{ path: HABITS, Component: () => "the habits" }],
  });
}

function say(data: unknown) {
  act(() => {
    serviceWorker.dispatchEvent(new MessageEvent("message", { data }));
  });
}

describe("NotificationOpener", () => {
  it("goes to the page the service worker says", async () => {
    open();

    say({ type: "open-page", path: `${HABITS}?due=today` });

    expect(await screen.findByText("the habits")).toBeTruthy();
  });

  it.each([
    ["it is on already", { type: "open-page", path: HABITS }],
    ["something else says", { type: "other", path: HABITS }],
    ["nothing says", null],
  ])("doesn't go to a page that %s", async (_which, data) => {
    vi.stubGlobal("location", new URL(`http://localhost${HABITS}`));
    open();

    say(data);

    await new Promise((resolve) => setTimeout(resolve, 20));
    expect(screen.queryByText("the habits")).toBeNull();
  });

  it("stops with the page", () => {
    const remove = vi.spyOn(serviceWorker, "removeEventListener");
    const { unmount } = open();

    unmount();

    expect(remove).toHaveBeenCalledWith("message", expect.any(Function));
  });

  it("does nothing in a browser with no service workers", () => {
    vi.stubGlobal("navigator", {});

    expect(() => open()).not.toThrow();
  });
});
