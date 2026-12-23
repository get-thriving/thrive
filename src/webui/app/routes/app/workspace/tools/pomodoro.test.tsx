import { act, fireEvent, screen } from "@testing-library/react";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import { renderWithProviders } from "@jupiter/core/testing/render";

import Pomodoro from "~/routes/app/workspace/tools/pomodoro";

async function showTimer() {
  const result = renderWithProviders(<Pomodoro />);
  await act(async () => {
    await vi.advanceTimersByTimeAsync(0);
  });
  return result;
}

async function tick(ms: number) {
  await act(async () => {
    await vi.advanceTimersByTimeAsync(ms);
  });
}

describe("the pomodoro timer", () => {
  beforeEach(() => {
    vi.useFakeTimers();
  });

  afterEach(() => {
    vi.useRealTimers();
  });

  it("counts down the short interval of a development instance and stops at zero", async () => {
    await showTimer();
    expect(screen.getByText("00m04s")).toBeTruthy();

    fireEvent.click(screen.getByRole("button", { name: "Start" }));
    await tick(1000);
    expect(screen.getByText("00m03s")).toBeTruthy();
    await tick(5000);

    expect(screen.getByText("00m00s")).toBeTruthy();
    expect(
      screen.getByRole("button", { name: "Start" }).hasAttribute("disabled"),
    ).toBe(true);
  });

  it("says once how long the interval was when it ends", async () => {
    const notifications: Array<{ title: string; body?: string }> = [];
    class FakeNotification {
      static permission = "granted";
      constructor(title: string, options?: { body?: string }) {
        notifications.push({ title, body: options?.body });
      }
    }
    class FakeAudio {
      play() {
        return Promise.resolve();
      }
    }
    vi.stubGlobal("Notification", FakeNotification);
    vi.stubGlobal("Audio", FakeAudio);
    try {
      await showTimer();
      fireEvent.click(screen.getByRole("button", { name: "Start" }));
      await tick(5000);
      await tick(1000);

      expect(notifications.map((n) => n.body)).toEqual([
        "Your 4 seconds Pomodoro interval is finished!",
      ]);
    } finally {
      vi.unstubAllGlobals();
    }
  });

  it("goes back to the whole interval when reset", async () => {
    await showTimer();
    fireEvent.click(screen.getByRole("button", { name: "Start" }));
    await tick(2000);

    fireEvent.click(screen.getByRole("button", { name: "Reset" }));
    await tick(2000);

    expect(screen.getByText("00m04s")).toBeTruthy();
    expect(
      screen.getByRole("button", { name: "Reset" }).hasAttribute("disabled"),
    ).toBe(true);
  });

  it("stops counting once the page is left", async () => {
    const { unmount } = await showTimer();
    fireEvent.click(screen.getByRole("button", { name: "Start" }));
    await tick(1000);

    unmount();

    expect(vi.getTimerCount()).toBe(0);
  });
});
