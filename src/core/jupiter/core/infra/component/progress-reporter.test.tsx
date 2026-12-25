import type { AuthTokenExt } from "@jupiter/webapi-client";
import { act, screen } from "@testing-library/react";
import { useState } from "react";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";

import ProgressReporter from "#/core/infra/component/progress-reporter";
import { renderWithProviders } from "#/core/testing/render";

const socket = vi.hoisted(() => ({
  url: "",
  lastJsonMessage: null as unknown,
  readyState: 1,
}));

vi.mock("react-use-websocket", () => ({
  default: (url: string) => {
    socket.url = url;
    return {
      lastJsonMessage: socket.lastJsonMessage,
      readyState: socket.readyState,
    };
  },
  ReadyState: {
    UNINSTANTIATED: -1,
    CONNECTING: 0,
    OPEN: 1,
    CLOSING: 2,
    CLOSED: 3,
  },
}));

// Draws the reporter again, as a message from the socket does.
function Page() {
  const [, setReceived] = useState(0);
  return (
    <>
      <button onClick={() => setReceived((it) => it + 1)}>receive</button>
      <ProgressReporter token={"tok" as AuthTokenExt} />
    </>
  );
}

describe("ProgressReporter", () => {
  beforeEach(() => {
    vi.useFakeTimers({ shouldAdvanceTime: true });
  });

  afterEach(() => {
    vi.useRealTimers();
    socket.lastJsonMessage = null;
  });

  it("connects with the token, and lists what the server says it does", async () => {
    const { user } = renderWithProviders(<Page />);
    const toggle = await screen.findByRole("button", {
      name: "Progress reporter",
    });
    expect(socket.url).toBe("wss://webapi.example/progress-reporter?token=tok");

    for (const message of [
      { type: "section", "section-name": "Habits" },
      { type: "entity-line", message: "Created Walk" },
    ]) {
      socket.lastJsonMessage = message;
      await user.click(screen.getByRole("button", { name: "receive" }));
      await act(async () => {
        await vi.advanceTimersByTimeAsync(500);
      });
    }
    // One line unseen.
    expect(toggle.textContent).toContain("1");

    await user.click(toggle);
    expect(screen.getByText("Progress reporter is open")).toBeTruthy();
    expect(screen.getByText("Section: Habits")).toBeTruthy();
    await act(async () => {
      await vi.advanceTimersByTimeAsync(500);
    });
    // Opening it does not list the last line again.
    expect(screen.getAllByText("Created Walk")).toHaveLength(1);

    await user.click(screen.getByRole("button", { name: "Clear" }));
    expect(screen.queryByText("Created Walk")).toBeNull();
    await user.click(screen.getByRole("button", { name: "Close" }));
    expect(screen.queryByText(/Progress reporter is/u)).toBeNull();
  });
});
