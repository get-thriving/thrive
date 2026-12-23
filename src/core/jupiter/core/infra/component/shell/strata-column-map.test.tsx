import { screen, within } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";

import {
  type StrataColumnsApi,
  StrataColumnsContext,
} from "#/core/infra/component/layout/strata-columns-context";
import { StrataColumnMap } from "#/core/infra/component/shell/strata-column-map";
import type { StrataPlacedSlot } from "#/core/infra/strata/strata-layout-for";
import { renderWithProviders } from "#/core/testing/render";

function slot(
  key: string,
  subject: number,
  state: string,
  focused = false,
): StrataPlacedSlot {
  return {
    key,
    subject,
    state,
    focused,
    inFocusedSubject: subject === 1,
  } as unknown as StrataPlacedSlot;
}

function show(slots: StrataPlacedSlot[], focusAt = vi.fn()) {
  return renderWithProviders(
    <StrataColumnsContext.Provider
      value={{ slots, focusAt } as unknown as StrataColumnsApi}
    >
      <StrataColumnMap />
      <p>page</p>
    </StrataColumnsContext.Provider>,
  );
}

describe("StrataColumnMap", () => {
  it("has a square for each column, grouped by subject, each going to its column", async () => {
    const focusAt = vi.fn();
    const { user } = show(
      [
        slot("habits", 0, "spine"),
        slot("habit", 1, "partial"),
        slot("split:notes", 1, "open", true),
      ],
      focusAt,
    );

    const map = await screen.findByRole("group", { name: "Open columns" });
    const squares = within(map).getAllByRole("button");
    expect(squares.map((it) => it.getAttribute("aria-label"))).toEqual([
      "Column 1 of 3, folded",
      "Column 2 of 3, partly shown",
      "Column 3 of 3, shown, focused",
    ]);
    expect(squares[2]).toHaveAttribute("aria-current", "true");
    const subjects = map.querySelectorAll("[data-subject]");
    expect(subjects).toHaveLength(2);
    expect(subjects[1]).toHaveAttribute("data-subject-focused", "true");

    await user.click(squares[0]);
    expect(focusAt).toHaveBeenCalledWith(0);
  });

  it("is not there for a single column", async () => {
    show([slot("habits", 0, "open", true)]);

    await screen.findByText("page");
    expect(screen.queryByRole("group")).toBeNull();
  });

  it("keeps the focused square in view once it scrolls", async () => {
    vi.spyOn(HTMLElement.prototype, "offsetLeft", "get").mockReturnValue(300);
    vi.spyOn(HTMLElement.prototype, "offsetWidth", "get").mockReturnValue(18);
    vi.spyOn(HTMLElement.prototype, "clientWidth", "get").mockReturnValue(100);
    show([slot("a", 0, "open"), slot("b", 1, "open", true)]);

    const map = await screen.findByRole("group", { name: "Open columns" });
    expect(map.scrollLeft).toBe(218);
    vi.restoreAllMocks();
  });
});
