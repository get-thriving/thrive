import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";

import { renderWithProviders } from "#/core/testing/render";
import { DeviceSeenKeeper } from "#/core/users/sub/device/components/device-seen-keeper";

const fetched = vi.fn();
let visibility: DocumentVisibilityState;

beforeEach(() => {
  vi.useFakeTimers({
    toFake: ["Date"],
    // Half an hour before midnight in Bucharest.
    now: new Date("2026-06-05T20:30:00Z"),
  });
  visibility = "visible";
  vi.spyOn(document, "visibilityState", "get").mockImplementation(
    () => visibility,
  );
  fetched.mockReset().mockImplementation(async () => new Response());
  vi.stubGlobal("fetch", fetched);
});

afterEach(() => {
  vi.useRealTimers();
  vi.unstubAllGlobals();
  vi.restoreAllMocks();
});

const open = () =>
  renderWithProviders(<DeviceSeenKeeper timezone="Europe/Bucharest" />);

const anHourLater = () => vi.setSystemTime(Date.now() + 60 * 60 * 1000);

const comeBack = () => document.dispatchEvent(new Event("visibilitychange"));

const click = () =>
  document.body.dispatchEvent(new Event("pointerdown", { bubbles: true }));

// Long enough for the answer to be looked at.
const settle = () => new Promise((resolve) => setTimeout(resolve, 0));

describe("DeviceSeenKeeper", () => {
  it.each([
    ["is come back to", comeBack],
    ["is clicked in", click],
  ])("says so once when a page %s on a new day", async (_what, use) => {
    open();
    anHourLater();

    use();
    use();
    await settle();
    use();

    expect(fetched.mock.calls).toEqual([
      ["/app/workspace/core/devices/seen", { method: "POST" }],
    ]);
  });

  it("is quiet on the day the page was loaded", () => {
    open();

    comeBack();
    click();

    expect(fetched).not.toHaveBeenCalled();
  });

  it("is quiet when the page goes out of sight", () => {
    open();
    anHourLater();
    visibility = "hidden";

    comeBack();

    expect(fetched).not.toHaveBeenCalled();
  });

  it.each([
    ["there is no network", async () => Promise.reject(new Error("Offline"))],
    ["the server fails", async () => new Response(null, { status: 500 })],
  ])("tries again on the next use when %s", async (_what, answer) => {
    const logged = vi.spyOn(console, "error").mockImplementation(() => {});
    fetched.mockImplementationOnce(answer);
    open();
    anHourLater();

    comeBack();
    await settle();
    expect(logged).toHaveBeenCalledOnce();
    click();
    await settle();
    click();

    expect(fetched).toHaveBeenCalledTimes(2);
  });

  it("stops once the page is gone", () => {
    const { unmount } = open();
    anHourLater();

    unmount();
    comeBack();
    click();

    expect(fetched).not.toHaveBeenCalled();
  });
});
