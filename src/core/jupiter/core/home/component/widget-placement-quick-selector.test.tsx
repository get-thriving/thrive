import type { HomeTab, HomeWidget } from "@jupiter/webapi-client";
import {
  HomeTabTarget,
  WidgetDimension,
  WidgetType,
} from "@jupiter/webapi-client";
import { screen, waitFor, within } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";

import { WidgetPlacementQuickSelector } from "#/core/home/component/widget-placement-quick-selector";
import {
  aBigScreenTab,
  aSmallScreenTab,
  aWidget,
} from "#/core/home/testing/home-tab";
import { renderWithProviders } from "#/core/testing/render";

// Two columns of three rows: the message of the day takes the first two rows
// of the first column, and the calendar runs down the second.
const BIG_TAB = aBigScreenTab("1", [
  ["10", "10", null],
  ["11", null, null],
]);
const BIG_WIDGETS = [
  aWidget("10", WidgetType.MOTD, WidgetDimension.DIM_2X1),
  aWidget("11", WidgetType.CALENDAR_DAY, WidgetDimension.DIM_KX1, 0, 1),
];

function show(
  target: HomeTabTarget,
  tab: HomeTab,
  widgets: HomeWidget[],
  highlight?: { row: number; col: number },
) {
  const onRowAndColChange = vi.fn();
  const result = renderWithProviders(
    <WidgetPlacementQuickSelector
      target={target}
      homeTab={tab}
      widgets={widgets}
      onRowAndColChange={onRowAndColChange}
      hightlightGeometry={
        highlight && { ...highlight, dimension: WidgetDimension.DIM_1X1 }
      }
    />,
  );
  return { ...result, onRowAndColChange };
}

describe("WidgetPlacementQuickSelector", () => {
  it("lays the big screen tab out, with the free cells to move to", async () => {
    const { user, onRowAndColChange } = show(
      HomeTabTarget.BIG_SCREEN,
      BIG_TAB,
      BIG_WIDGETS,
    );

    await user.click(screen.getByRole("button", { name: "Pick" }));
    const dialog = within(screen.getByRole("dialog"));
    expect(dialog.getByText("Message of the Day")).toBeTruthy();
    expect(dialog.getByText("Calendar For Today")).toBeTruthy();
    // The cell under the message is free; those under the calendar are
    // taken by it, as it runs to the bottom.
    const moves = dialog.getAllByRole("button", { name: "Move" });
    expect(moves.length).toBe(1);

    await user.click(moves[0]);

    expect(onRowAndColChange).toHaveBeenCalledWith(2, 0);
    await waitFor(() => expect(screen.queryByRole("dialog")).toBeNull());
  });

  it("shows where the widget being placed is now, on a big screen too", async () => {
    const { user } = show(HomeTabTarget.BIG_SCREEN, BIG_TAB, BIG_WIDGETS, {
      row: 2,
      col: 0,
    });

    await user.click(screen.getByRole("button", { name: "Pick" }));
    const move = within(screen.getByRole("dialog")).getByRole("button", {
      name: "Move",
    });

    expect(getComputedStyle(move).backgroundColor).not.toBe("transparent");
  });

  it("lists a phone tab's widgets top to bottom", async () => {
    const { user, onRowAndColChange } = show(
      HomeTabTarget.SMALL_SCREEN,
      aSmallScreenTab("2", ["10", "10", null, "11"]),
      [
        aWidget("10", WidgetType.MOTD, WidgetDimension.DIM_2X1),
        aWidget("11", WidgetType.CALENDAR_DAY, WidgetDimension.DIM_1X1, 3),
      ],
    );

    await user.click(screen.getByRole("button", { name: "Pick" }));
    const dialog = within(screen.getByRole("dialog"));
    expect(dialog.getAllByText("Message of the Day").length).toBe(1);
    await user.click(dialog.getByRole("button", { name: "Move" }));

    expect(onRowAndColChange).toHaveBeenCalledWith(2, 0);
  });

  it("can be closed without moving anything", async () => {
    const { user, onRowAndColChange } = show(
      HomeTabTarget.BIG_SCREEN,
      BIG_TAB,
      BIG_WIDGETS,
    );

    await user.click(screen.getByRole("button", { name: "Pick" }));
    await user.click(screen.getByRole("button", { name: "Cancel" }));

    expect(onRowAndColChange).not.toHaveBeenCalled();
  });
});
