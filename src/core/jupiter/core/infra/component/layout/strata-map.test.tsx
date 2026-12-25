import { act, fireEvent, render, screen } from "@testing-library/react";
import { createMemoryRouter, RouterProvider } from "react-router";
import { afterEach, describe, expect, it, vi } from "vitest";

import {
  type StrataColumnsApi,
  StrataColumnsContext,
} from "#/core/infra/component/layout/strata-columns-context";
import { strataJumpTo } from "#/core/infra/component/layout/strata-jump-to";
import { StrataMap } from "#/core/infra/component/layout/strata-map";
import { strataMapColumns } from "#/core/infra/component/layout/strata-map-columns";
import { DEFAULT_KEY_BINDINGS } from "#/core/infra/strata/strata-key-defaults";
import type { StrataMapColumn } from "#/core/infra/strata/strata-map-column";
import { Providers } from "#/core/testing/render";

vi.mock("#/core/infra/component/use-strata-key-bindings", () => ({
  useStrataKeyBindings: () => DEFAULT_KEY_BINDINGS,
}));
vi.mock("#/core/infra/component/layout/strata-map-columns", () => ({
  strataMapColumns: vi.fn(),
}));
vi.mock("#/core/infra/component/layout/strata-jump-to", () => ({
  strataJumpTo: vi.fn(),
}));

const COLUMNS: StrataMapColumn[] = [
  {
    key: "habits",
    label: "Habits",
    subject: 0,
    focused: false,
    state: "spine",
    sections: [],
  },
  {
    key: "habit",
    label: "Walk",
    subject: 1,
    focused: true,
    state: "full",
    sections: [{ id: "notes", title: "Notes" }],
  },
];

const API = { slots: [] } as unknown as StrataColumnsApi;

function show() {
  const router = createMemoryRouter(
    [
      {
        path: "*",
        Component: () => (
          <Providers>
            <StrataColumnsContext.Provider value={API}>
              <StrataMap />
              <p>page</p>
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
    fireEvent.keyDown(window, { key });
  });
}

function map(): HTMLElement | null {
  return screen.queryByRole("dialog", { name: "Jump to a column or section" });
}

describe("StrataMap", () => {
  afterEach(() => {
    vi.mocked(strataMapColumns).mockReset();
  });

  it("draws the columns and their sections on a, and goes where a label says", async () => {
    vi.mocked(strataMapColumns).mockReturnValue(COLUMNS);
    show();
    await screen.findByText("page");

    press("a");
    expect(map()).not.toBeNull();
    expect(screen.getByText("folded")).toBeTruthy();
    const notes = screen.getByRole("button", {
      name: "Go to the Notes section",
    });
    const label = notes
      .querySelector("[data-strata-map-label]")!
      .getAttribute("data-strata-map-label")!;

    for (const letter of label) {
      press(letter);
    }
    expect(strataJumpTo).toHaveBeenCalledWith(
      { kind: "section", columnKey: "habit", sectionId: "notes" },
      API,
    );
    expect(map()).toBeNull();
  });

  it("goes to a column on a click", async () => {
    vi.mocked(strataMapColumns).mockReturnValue(COLUMNS);
    show();
    await screen.findByText("page");

    press("a");
    fireEvent.click(
      screen.getByRole("button", { name: "Go to the Habits column" }),
    );
    expect(strataJumpTo).toHaveBeenCalledWith(
      { kind: "column", columnKey: "habits" },
      API,
    );
  });

  it("leaves on Escape, a click around it, or another page", async () => {
    vi.mocked(strataMapColumns).mockReturnValue(COLUMNS);
    const router = show();
    await screen.findByText("page");

    press("a");
    press("Escape");
    expect(map()).toBeNull();

    press("a");
    fireEvent.click(map()!);
    expect(map()).toBeNull();

    press("a");
    await act(async () => {
      await router.navigate("/chores");
    });
    expect(map()).toBeNull();
  });

  it("has nothing to draw for a single place to go", async () => {
    vi.mocked(strataMapColumns).mockReturnValue([COLUMNS[0]]);
    show();
    await screen.findByText("page");

    press("a");
    expect(map()).toBeNull();
  });
});
