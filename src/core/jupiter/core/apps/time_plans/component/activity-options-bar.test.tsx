import { screen } from "@testing-library/react";
import { describe, expect, it } from "vitest";

import { ActivityOptionsBar } from "#/core/apps/time_plans/component/activity-options-bar";
import { OnAPhone } from "#/core/testing/on-a-phone";
import { renderWithProviders } from "#/core/testing/render";

function directionOf(text: string): string {
  return getComputedStyle(screen.getByText(text).parentElement!).flexDirection;
}

describe("ActivityOptionsBar", () => {
  it("lays its options out in a row, and in a column on a phone", () => {
    renderWithProviders(
      <>
        <ActivityOptionsBar>
          <span>Kind</span>
          <span>Feasability</span>
        </ActivityOptionsBar>
        <OnAPhone>
          <ActivityOptionsBar>
            <span>Phone kind</span>
          </ActivityOptionsBar>
        </OnAPhone>
      </>,
    );

    expect(directionOf("Kind")).toBe("row");
    expect(directionOf("Phone kind")).toBe("column");
    expect(
      getComputedStyle(screen.getByText("Kind").parentElement!.parentElement!)
        .position,
    ).toBe("sticky");
  });
});
