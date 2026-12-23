import { act, fireEvent, render, screen } from "@testing-library/react";
import { createMemoryRouter, RouterProvider, useLocation } from "react-router";
import { afterEach, describe, expect, it, vi } from "vitest";

import { StrataAppMenu } from "#/core/infra/component/layout/strata-app-menu";
import { DEFAULT_KEY_BINDINGS } from "#/core/infra/strata/strata-key-defaults";
import { Providers } from "#/core/testing/render";

vi.mock("#/core/infra/component/use-strata-key-bindings", () => ({
  useStrataKeyBindings: () => DEFAULT_KEY_BINDINGS,
}));

function Where() {
  return <p>at {useLocation().pathname}</p>;
}

function show() {
  const router = createMemoryRouter(
    [
      {
        path: "*",
        Component: () => (
          <Providers>
            <StrataAppMenu />
            <Where />
          </Providers>
        ),
      },
    ],
    { initialEntries: ["/app/workspace"] },
  );
  render(<RouterProvider router={router} />);
  return router;
}

function press(key: string, init: KeyboardEventInit = {}) {
  act(() => {
    fireEvent.keyDown(window, { key, ...init });
  });
}

function menu(): HTMLElement | null {
  return screen.queryByRole("dialog", { name: "Jump to an app or page" });
}

function labelOf(name: string): string {
  return screen
    .getByRole("button", { name: `Go to ${name}` })
    .querySelector("[data-strata-app-menu-label]")!
    .getAttribute("data-strata-app-menu-label")!;
}

describe("StrataAppMenu", () => {
  afterEach(() => {
    vi.restoreAllMocks();
  });

  it("opens on q, and goes to the place a label is typed for", async () => {
    show();
    await screen.findByText("at /app/workspace");

    press("q");
    expect(menu()).not.toBeNull();
    for (const letter of labelOf("Settings")) {
      press(letter);
    }

    expect(await screen.findByText(/^at .*settings/u)).toBeTruthy();
    expect(menu()).toBeNull();
  });

  it("opens what is outside the app in a tab of its own", async () => {
    const open = vi.spyOn(window, "open").mockReturnValue(null);
    show();
    await screen.findByText("at /app/workspace");

    press("q");
    fireEvent.click(screen.getByRole("button", { name: "Go to Help" }));

    expect(open).toHaveBeenCalledWith(
      "https://docs.example/",
      "_blank",
      "noopener,noreferrer",
    );
    expect(menu()).toBeNull();
  });

  it("opens a place in a new tab when a letter is typed with shift", async () => {
    const open = vi.spyOn(window, "open").mockReturnValue(null);
    show();
    await screen.findByText("at /app/workspace");

    press("q");
    const label = labelOf("Settings");
    press(label[0].toUpperCase(), { shiftKey: true });
    for (const letter of label.slice(1)) {
      press(letter);
    }

    expect(open).toHaveBeenCalledWith(
      expect.stringContaining("settings"),
      "_blank",
      "noopener,noreferrer",
    );
  });

  it("leaves on Escape, a click around it, or leaving the window", async () => {
    show();
    await screen.findByText("at /app/workspace");

    press("q");
    press("Escape");
    expect(menu()).toBeNull();

    press("q");
    fireEvent.click(menu()!);
    expect(menu()).toBeNull();

    press("q");
    act(() => {
      fireEvent.blur(window);
    });
    expect(menu()).toBeNull();
  });

  it("does not open over another menu", async () => {
    show();
    await screen.findByText("at /app/workspace");
    const other = document.createElement("div");
    other.setAttribute("data-strata-map", "true");
    document.body.appendChild(other);

    press("q");
    expect(menu()).toBeNull();
    other.remove();
  });
});
