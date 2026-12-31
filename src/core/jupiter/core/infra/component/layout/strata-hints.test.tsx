import { act, fireEvent, render, screen } from "@testing-library/react";
import { createMemoryRouter, RouterProvider } from "react-router";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";

import { strataActivateHintTarget } from "#/core/infra/component/layout/strata-activate-hint-target";
import { StrataHints } from "#/core/infra/component/layout/strata-hints";
import { strataHintTargets } from "#/core/infra/component/layout/strata-hint-targets";
import { DEFAULT_KEY_BINDINGS } from "#/core/infra/strata/strata-key-defaults";
import { Providers } from "#/core/testing/render";

vi.mock("#/core/infra/component/use-strata-key-bindings", () => ({
  useStrataKeyBindings: () => DEFAULT_KEY_BINDINGS,
}));
vi.mock("#/core/infra/component/layout/strata-hint-targets", () => ({
  strataHintTargets: vi.fn(),
}));
vi.mock("#/core/infra/component/layout/strata-activate-hint-target", () => ({
  strataActivateHintTarget: vi.fn(),
}));

function show() {
  const router = createMemoryRouter(
    [
      {
        path: "*",
        Component: () => (
          <Providers>
            <StrataHints />
            <section data-strata-column data-strata-column-label="Habits">
              <a href="/a" id="a">
                A
              </a>
              <button id="b">B</button>
            </section>
          </Providers>
        ),
      },
    ],
    { initialEntries: ["/habits"] },
  );
  render(<RouterProvider router={router} />);
  return router;
}

function press(key: string, init: KeyboardEventInit = {}) {
  act(() => {
    fireEvent.keyDown(window, { key, ...init });
  });
}

function hints(): string[] {
  return Array.from(document.querySelectorAll("[data-strata-hint]")).map((it) =>
    it.getAttribute("data-strata-hint")!,
  );
}

function status(): string | null {
  return (
    document.querySelector("[data-strata-hints-status]")?.textContent ?? null
  );
}

describe("StrataHints", () => {
  beforeEach(() => {
    vi.spyOn(HTMLElement.prototype, "getBoundingClientRect").mockReturnValue({
      left: 10,
      top: 10,
      right: 100,
      bottom: 30,
      width: 90,
      height: 20,
    } as DOMRect);
  });

  afterEach(() => {
    vi.restoreAllMocks();
  });

  it("labels what can be pressed on s, and does what a label is typed for", async () => {
    show();
    await screen.findByText("A");
    vi.mocked(strataHintTargets).mockReturnValue([
      document.getElementById("a")!,
      document.getElementById("b")!,
    ]);

    press("s");
    const labels = hints();
    expect(labels).toHaveLength(2);
    expect(status()).toContain("Go to");

    for (const letter of labels[1]) {
      press(letter);
    }
    expect(strataActivateHintTarget).toHaveBeenCalledWith(
      document.getElementById("b"),
      { newTab: false },
    );
    expect(hints()).toEqual([]);
  });

  it("does nothing on s with nothing to label", async () => {
    show();
    await screen.findByText("A");
    vi.mocked(strataHintTargets).mockReturnValue([]);

    press("s");
    expect(status()).toBeNull();
  });

  it("ignores letters no label has, and leaves on Escape, a click or a new page", async () => {
    const router = show();
    await screen.findByText("A");
    vi.mocked(strataHintTargets).mockReturnValue([
      document.getElementById("a")!,
    ]);

    press("s");
    const before = status();
    // Not a letter of any label: nothing changes.
    press("z");
    press("9");
    expect(status()).toBe(before);
    press("Escape");
    expect(status()).toBeNull();

    press("s");
    act(() => {
      fireEvent.mouseDown(window);
    });
    expect(status()).toBeNull();

    press("s");
    await act(async () => {
      await router.navigate("/chores");
    });
    expect(status()).toBeNull();
  });

  it("opens in a new tab with shift held, in a browser", async () => {
    show();
    await screen.findByText("A");
    const many = Array.from({ length: 30 }, () =>
      document.getElementById("a")!,
    );
    vi.mocked(strataHintTargets).mockReturnValue(many);

    press("s");
    expect(status()).toContain("⇧ for a new tab");
    const label = hints().find((it) => it.length > 1)!;
    press(label[0].toUpperCase(), { shiftKey: true });
    expect(status()).toContain("Go to, new tab");
    press(label[1]);
    expect(strataActivateHintTarget).toHaveBeenCalledWith(
      document.getElementById("a"),
      { newTab: true },
    );
  });

  it("names the columns the labels go to", async () => {
    show();
    await screen.findByText("A");
    vi.mocked(strataHintTargets).mockReturnValue([
      document.getElementById("a")!,
    ]);

    press("s");
    expect(
      document.querySelector("[data-strata-hint-column='Habits']"),
    ).not.toBeNull();
  });
});
