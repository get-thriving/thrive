import { WorkspaceFeature } from "@jupiter/webapi-client";
import { act, fireEvent, render, screen } from "@testing-library/react";
import { createMemoryRouter, RouterProvider, useLocation } from "react-router";
import { describe, expect, it, vi } from "vitest";

import {
  type StrataColumnsApi,
  StrataColumnsContext,
} from "#/core/infra/component/layout/strata-columns-context";
import { StrataNewMenu } from "#/core/infra/component/layout/strata-new-menu";
import { DEFAULT_KEY_BINDINGS } from "#/core/infra/strata/strata-key-defaults";
import { Providers } from "#/core/testing/render";
import { aWorkspace } from "#/core/workspaces/testing/workspace";

vi.mock("#/core/infra/component/use-strata-key-bindings", () => ({
  useStrataKeyBindings: () => DEFAULT_KEY_BINDINGS,
}));

function Where() {
  return <p>at {useLocation().pathname}</p>;
}

function show(options: { phone?: boolean; closed?: WorkspaceFeature[] } = {}) {
  const router = createMemoryRouter(
    [
      {
        path: "*",
        Component: () => (
          <Providers
            topLevelInfo={{ workspace: aWorkspace(options.closed ?? []) }}
          >
            <StrataColumnsContext.Provider
              value={
                { phone: options.phone ?? false } as unknown as StrataColumnsApi
              }
            >
              <StrataNewMenu />
              <Where />
            </StrataColumnsContext.Provider>
          </Providers>
        ),
      },
    ],
    { initialEntries: ["/app/workspace"] },
  );
  render(<RouterProvider router={router} />);
  return router;
}

function menu(): HTMLElement | null {
  return screen.queryByRole("dialog", { name: "Create something new" });
}

function press(key: string) {
  act(() => {
    fireEvent.keyDown(window, { key });
  });
}

describe("StrataNewMenu", () => {
  it("opens on n, and goes to make what its label is typed for", async () => {
    show();
    await screen.findByText("at /app/workspace");

    press("n");
    expect(menu()).not.toBeNull();
    const habit = screen.getByRole("button", { name: "New Habit" });
    const label = habit
      .querySelector("[data-strata-new-menu-label]")!
      .getAttribute("data-strata-new-menu-label")!;

    for (const letter of label) {
      press(letter);
    }
    expect(
      await screen.findByText(/^at \/app\/workspace\/.*habits/u),
    ).toBeTruthy();
    expect(menu()).toBeNull();
  });

  it("goes there on a click too", async () => {
    show();
    await screen.findByText("at /app/workspace");
    press("n");

    fireEvent.click(screen.getByRole("button", { name: "New Habit" }));
    expect(await screen.findByText(/habits/u)).toBeTruthy();
  });

  it("dims what the letters typed rule out, takes one back, and leaves", async () => {
    show();
    await screen.findByText("at /app/workspace");
    press("n");

    const typed = () =>
      document.querySelector("[data-strata-new-menu-typed]")!.textContent;
    expect(typed()).toBe("type a label");
    // Some labels are two letters: the first narrows, and can be taken back.
    const long = Array.from(
      document.querySelectorAll("[data-strata-new-menu-label]"),
    )
      .map((it) => it.getAttribute("data-strata-new-menu-label")!)
      .find((it) => it.length > 1)!;
    press(long[0]);
    expect(typed()).toBe(long[0]);
    expect(menu()).not.toBeNull();
    press("Backspace");
    expect(typed()).toBe("type a label");

    press("Escape");
    expect(menu()).toBeNull();
  });

  it("leaves on a click around it, or on leaving the window", async () => {
    show();
    await screen.findByText("at /app/workspace");

    press("n");
    fireEvent.click(menu()!);
    expect(menu()).toBeNull();

    press("n");
    act(() => {
      fireEvent.blur(window);
    });
    expect(menu()).toBeNull();
  });

  it("has only what the workspace's features open", async () => {
    show({ closed: [WorkspaceFeature.HABITS] });
    await screen.findByText("at /app/workspace");
    press("n");

    expect(screen.queryByRole("button", { name: "New Habit" })).toBeNull();
    expect(screen.getAllByRole("button").length).toBeGreaterThan(0);
  });

  it("does not open on a phone", async () => {
    show({ phone: true });
    await screen.findByText("at /app/workspace");
    press("n");

    expect(menu()).toBeNull();
  });
});
