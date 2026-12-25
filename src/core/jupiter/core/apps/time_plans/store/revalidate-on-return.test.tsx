import { act, screen } from "@testing-library/react";
import { useLoaderData } from "react-router";
import { afterEach, describe, expect, it, vi } from "vitest";

import {
  REVALIDATE_AFTER_AWAY_MS,
  shouldRevalidateOnReturn,
  useRevalidateOnReturn,
} from "#/core/apps/time_plans/store/revalidate-on-return";
import { renderRoute } from "#/core/testing/render";

describe("shouldRevalidateOnReturn", () => {
  const away = {
    awayMs: REVALIDATE_AFTER_AWAY_MS,
    pendingMutations: 0,
    busy: false,
  };

  it("reloads after being away long enough", () => {
    expect(shouldRevalidateOnReturn(away)).toBe(true);
  });

  it("doesn't reload after a short look elsewhere", () => {
    expect(
      shouldRevalidateOnReturn({
        ...away,
        awayMs: REVALIDATE_AFTER_AWAY_MS - 1,
      }),
    ).toBe(false);
  });

  it("doesn't reload while edits are still being saved", () => {
    expect(shouldRevalidateOnReturn({ ...away, pendingMutations: 1 })).toBe(
      false,
    );
  });

  it("doesn't reload while navigating or already reloading", () => {
    expect(shouldRevalidateOnReturn({ ...away, busy: true })).toBe(false);
  });

  it("takes a different threshold", () => {
    expect(shouldRevalidateOnReturn({ ...away, awayMs: 1000 }, 1000)).toBe(
      true,
    );
  });
});

describe("useRevalidateOnReturn", () => {
  let now = 0;
  let visibility: DocumentVisibilityState = "visible";

  afterEach(() => {
    vi.restoreAllMocks();
    visibility = "visible";
  });

  function Probe(props: { pending: number }) {
    useRevalidateOnReturn(props.pending, 1000);
    return <p>Loaded {useLoaderData<number>()} times</p>;
  }

  async function showProbe(pending = 0) {
    vi.spyOn(Date, "now").mockImplementation(() => now);
    vi.spyOn(document, "visibilityState", "get").mockImplementation(
      () => visibility,
    );
    let loads = 0;
    const result = renderRoute(
      { default: () => <Probe pending={pending} /> },
      { loader: () => ++loads },
    );
    await screen.findByText("Loaded 1 times", {}, RELOAD);
    return result;
  }

  // A reload goes through the router and renders the page again, which can
  // take more than the second Testing Library waits by default when the whole
  // suite runs at once.
  const RELOAD = { timeout: 5000 };

  function goTo(state: DocumentVisibilityState, at: number) {
    now = at;
    visibility = state;
    act(() => {
      document.dispatchEvent(new Event("visibilitychange"));
    });
  }

  it("reloads on coming back after long enough", async () => {
    await showProbe();

    goTo("hidden", 0);
    goTo("visible", 1000);

    expect(await screen.findByText("Loaded 2 times", {}, RELOAD)).toBeTruthy();
  });

  it("doesn't reload after a short look elsewhere", async () => {
    await showProbe();

    goTo("hidden", 0);
    goTo("visible", 999);

    await act(() => new Promise((resolve) => setTimeout(resolve, 50)));
    expect(screen.getByText("Loaded 1 times")).toBeTruthy();
  });

  it("doesn't reload while edits are still being saved", async () => {
    await showProbe(1);

    goTo("hidden", 0);
    goTo("visible", 5000);

    await act(() => new Promise((resolve) => setTimeout(resolve, 50)));
    expect(screen.getByText("Loaded 1 times")).toBeTruthy();
  });

  it("counts the time away from when the page started hidden", async () => {
    visibility = "hidden";
    now = 0;
    await showProbe();

    goTo("visible", 2000);

    expect(await screen.findByText("Loaded 2 times", {}, RELOAD)).toBeTruthy();
  });

  it("doesn't reload on being shown without having been hidden", async () => {
    await showProbe();

    goTo("visible", 5000);

    await act(() => new Promise((resolve) => setTimeout(resolve, 50)));
    expect(screen.getByText("Loaded 1 times")).toBeTruthy();
  });

  it("stops listening once gone", async () => {
    const { unmount } = await showProbe();
    const removed = vi.spyOn(document, "removeEventListener");

    unmount();

    expect(removed).toHaveBeenCalledWith(
      "visibilitychange",
      expect.any(Function),
    );
  });
});
