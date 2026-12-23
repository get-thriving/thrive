import { act, fireEvent, render, screen } from "@testing-library/react";
import { createMemoryRouter, RouterProvider } from "react-router";
import { beforeEach, describe, expect, it, vi } from "vitest";

import { strataActivateHintTarget } from "#/core/infra/component/layout/strata-activate-hint-target";
import {
  type StrataColumnsApi,
  StrataColumnsContext,
} from "#/core/infra/component/layout/strata-columns-context";
import { strataEnterEditable } from "#/core/infra/component/layout/strata-enter-editable";
import { StrataFind } from "#/core/infra/component/layout/strata-find";
import { strataFindMatches } from "#/core/infra/component/layout/strata-find-matches";
import { strataOpenItem } from "#/core/infra/component/layout/strata-open-item";
import { DEFAULT_KEY_BINDINGS } from "#/core/infra/strata/strata-key-defaults";
import { Providers } from "#/core/testing/render";

vi.mock("#/core/infra/component/use-strata-key-bindings", () => ({
  useStrataKeyBindings: () => DEFAULT_KEY_BINDINGS,
}));
vi.mock("#/core/infra/component/layout/strata-find-matches", () => ({
  strataFindMatches: vi.fn(),
}));
vi.mock("#/core/infra/component/layout/strata-scroll-to-centre", () => ({
  strataScrollToCentre: vi.fn(),
}));
vi.mock("#/core/infra/component/layout/strata-open-item", () => ({
  strataOpenItem: vi.fn(),
}));
vi.mock("#/core/infra/component/layout/strata-activate-hint-target", () => ({
  strataActivateHintTarget: vi.fn(),
}));
vi.mock("#/core/infra/component/layout/strata-enter-editable", () => ({
  strataEnterEditable: vi.fn(),
}));
vi.mock("#/core/infra/component/layout/use-strata-after-open", () => ({
  strataItemOpensColumn: () => true,
}));

// Every place a word is in the page's columns, as the real search finds it.
function findIn(query: string): Range[] {
  if (query.trim() === "") {
    return [];
  }
  const ranges: Range[] = [];
  const walker = document.createTreeWalker(
    document.querySelector("[data-strata-column]")!,
    NodeFilter.SHOW_TEXT,
  );
  for (let node = walker.nextNode(); node !== null; node = walker.nextNode()) {
    const at = node.textContent!.indexOf(query);
    if (at >= 0) {
      const range = document.createRange();
      range.setStart(node, at);
      range.setEnd(node, at + query.length);
      ranges.push(range);
    }
  }
  return ranges;
}

const api = {
  focusColumn: vi.fn(),
  focusIn: vi.fn(),
  offsetLeft: 0,
} as unknown as StrataColumnsApi;

function show() {
  const router = createMemoryRouter(
    [
      {
        path: "*",
        Component: () => (
          <Providers>
            <StrataColumnsContext.Provider value={api}>
              <StrataFind />
              <section
                data-strata-column
                data-strata-column-key="habits"
                tabIndex={-1}
              >
                <div data-strata-item tabIndex={-1} id="walk">
                  Walk the dog
                </div>
                <div data-strata-item tabIndex={-1} id="run">
                  Run with the dog
                </div>
                <button id="press">Press the dog</button>
                <div contentEditable="true" suppressContentEditableWarning>
                  Note on a cat
                </div>
              </section>
              <button id="elsewhere">Elsewhere</button>
            </StrataColumnsContext.Provider>
          </Providers>
        ),
      },
    ],
    { initialEntries: ["/habits"] },
  );
  render(<RouterProvider router={router} />);
  return router;
}

function press(key: string) {
  act(() => {
    fireEvent.keyDown(document.activeElement ?? window, { key });
  });
}

function field(): HTMLInputElement | null {
  return screen.queryByRole("textbox", { name: "Find in the open columns" });
}

function type(text: string) {
  act(() => {
    fireEvent.change(field()!, { target: { value: text } });
  });
}

function status(): string {
  return document.querySelector("[aria-live]")!.textContent!;
}

describe("StrataFind", () => {
  beforeEach(() => {
    vi.mocked(strataFindMatches).mockImplementation(findIn);
    vi.spyOn(document, "hasFocus").mockReturnValue(true);
  });

  it("opens a field on f, and counts and steps through what it finds", async () => {
    show();
    await screen.findByText("Walk the dog");

    press("f");
    expect(document.activeElement).toBe(field());
    type("dog");
    expect(status()).toBe("1/3");
    press("ArrowDown");
    expect(status()).toBe("2/3");
    press("ArrowUp");
    press("ArrowUp");
    expect(status()).toBe("3/3");

    type("zebra");
    expect(status()).toBe("no matches");
  });

  it("opens the item a match is in on Enter, and ends the search", async () => {
    show();
    await screen.findByText("Walk the dog");

    press("f");
    type("Run");
    press("Enter");

    expect(field()).toBeNull();
    expect(document.activeElement?.id).toBe("run");
    expect(strataOpenItem).toHaveBeenCalledWith(document.getElementById("run"));
    expect(api.focusColumn).toHaveBeenCalledWith("habits", false);
    expect(api.focusIn).toHaveBeenCalled();
  });

  it("presses the button a match is in", async () => {
    show();
    await screen.findByText("Walk the dog");

    press("f");
    type("Press");
    press("Enter");

    expect(strataActivateHintTarget).toHaveBeenCalledWith(
      document.getElementById("press"),
    );
  });

  it("goes into the note a match is in", async () => {
    vi.mocked(strataEnterEditable).mockReturnValue(true);
    show();
    await screen.findByText("Walk the dog");

    press("f");
    type("cat");
    press("Enter");

    expect(strataEnterEditable).toHaveBeenCalled();
    expect(strataOpenItem).not.toHaveBeenCalled();
  });

  it("puts the keyboard back on Escape, and keeps the query for next time", async () => {
    show();
    await screen.findByText("Walk the dog");
    document.getElementById("elsewhere")!.focus();

    press("f");
    type("Walk");
    press("Escape");
    expect(field()).toBeNull();
    expect(document.activeElement?.id).toBe("elsewhere");

    press("f");
    expect(field()!.value).toBe("Walk");
    expect(status()).toBe("1/1");
  });

  it("ends on a click elsewhere, or a move to another page", async () => {
    const router = show();
    await screen.findByText("Walk the dog");

    press("f");
    act(() => {
      fireEvent.blur(field()!);
    });
    expect(field()).toBeNull();

    press("f");
    await act(async () => {
      await router.navigate("/chores");
    });
    expect(field()).toBeNull();
  });
});
