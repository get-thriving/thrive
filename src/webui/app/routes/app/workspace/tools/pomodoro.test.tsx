import { act, fireEvent, screen } from "@testing-library/react";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import { Env } from "@jupiter/webapi-client";
import { useContext, type ReactNode } from "react";
import { GlobalPropertiesContext } from "@jupiter/core/config-client";
import { renderWithProviders } from "@jupiter/core/testing/render";
import { itExplainsLoadErrors } from "@jupiter/core/testing/route-page";

import * as page from "~/routes/app/workspace/tools/pomodoro";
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

function InProduction({ children }: { children: ReactNode }) {
  const defaults = useContext(GlobalPropertiesContext);
  return (
    <GlobalPropertiesContext.Provider
      value={{ ...defaults, env: Env.PRODUCTION }}
    >
      {children}
    </GlobalPropertiesContext.Provider>
  );
}

describe("the pomodoro timer, in production", () => {
  it("runs for 25 minutes and says so in minutes", async () => {
    const notifications: Array<string | undefined> = [];
    class FakeNotification {
      static permission = "granted";
      constructor(_title: string, options?: { body?: string }) {
        notifications.push(options?.body);
      }
    }
    vi.stubGlobal("Notification", FakeNotification);
    vi.stubGlobal(
      "Audio",
      class {
        play() {
          return Promise.resolve();
        }
      },
    );
    vi.useFakeTimers();
    try {
      renderWithProviders(
        <InProduction>
          <Pomodoro />
        </InProduction>,
      );
      await tick(0);
      expect(screen.getByText("25m00s")).toBeTruthy();

      fireEvent.click(screen.getByRole("button", { name: "Start" }));
      await tick(25 * 60 * 1000);
      expect(screen.getByText("00m00s")).toBeTruthy();
      await tick(1000);

      expect(notifications).toEqual([
        "Your 25 minutes Pomodoro interval is finished!",
      ]);
    } finally {
      vi.useRealTimers();
      vi.unstubAllGlobals();
    }
  });
});

describe("the pomodoro timer's notifications", () => {
  afterEach(() => {
    vi.unstubAllGlobals();
  });

  it("asks to send them, and says once they are allowed", async () => {
    class FakeNotification {
      static permission = "default";
      static requestPermission = vi.fn(() => Promise.resolve("granted"));
    }
    vi.stubGlobal("Notification", FakeNotification);
    renderWithProviders(<Pomodoro />);

    fireEvent.click(
      await screen.findByRole("button", { name: "Enable Notif." }),
    );

    expect(
      await screen.findByRole("button", { name: "Notif. Allowed" }),
    ).toBeDisabled();
    expect(FakeNotification.requestPermission).toHaveBeenCalledOnce();
  });

  it("says when they are blocked", async () => {
    vi.stubGlobal(
      "Notification",
      class {
        static permission = "denied";
      },
    );
    renderWithProviders(<Pomodoro />);

    expect(
      await screen.findByRole("button", { name: "Notif. Blocked" }),
    ).toBeDisabled();
  });

  it("offers nothing where the browser has none", async () => {
    vi.stubGlobal("Notification", undefined);
    delete (window as { Notification?: unknown }).Notification;
    renderWithProviders(<Pomodoro />);

    expect(await screen.findByRole("button", { name: "Start" })).toBeTruthy();
    expect(screen.queryByRole("button", { name: /Notif\./ })).toBeNull();
  });
});

describe("the pomodoro timer, shown as a route", () => {
  itExplainsLoadErrors(page, {
    path: "/app/workspace/tools/pomodoro",
    error: "There was an error with the pomodoro timing! Please try again!",
  });
});
