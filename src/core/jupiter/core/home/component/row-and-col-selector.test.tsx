import {
  HomeTabTarget,
  WidgetDimension,
  WidgetType,
} from "@jupiter/webapi-client";
import { screen, within } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";

import { RowAndColSelector } from "#/core/home/component/row-and-col-selector";
import { aSmallScreenTab, aWidget } from "#/core/home/testing/home-tab";
import { renderWithProviders } from "#/core/testing/render";

function field(name: string): HTMLInputElement {
  return document.querySelector<HTMLInputElement>(`input[name='${name}']`)!;
}

describe("RowAndColSelector", () => {
  it("shows where the widget goes, and moves it to the place picked", async () => {
    const onRowAndColChange = vi.fn();
    const { user } = renderWithProviders(
      <RowAndColSelector
        namePrefix="widget"
        target={HomeTabTarget.SMALL_SCREEN}
        homeTab={aSmallScreenTab("1", ["10", null, null])}
        widgets={[aWidget("10", WidgetType.MOTD, WidgetDimension.DIM_1X1)]}
        row={1}
        col={0}
        onRowAndColChange={onRowAndColChange}
        inputsEnabled
      />,
    );

    expect(field("widgetRow").value).toBe("1");
    expect(field("widgetCol").value).toBe("0");
    // Typed in, the place is not changed: it is picked.
    expect(field("widgetRow").readOnly).toBe(true);

    await user.click(screen.getByRole("button", { name: "Pick" }));
    const moves = within(screen.getByRole("dialog")).getAllByRole("button", {
      name: "Move",
    });
    await user.click(moves[1]);

    expect(field("widgetRow").value).toBe("2");
    expect(onRowAndColChange).toHaveBeenCalledWith(2, 0);
  });
});
