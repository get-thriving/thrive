import type { WidgetGeometry } from "@jupiter/webapi-client";
import { screen } from "@testing-library/react";
import { DateTime } from "luxon";
import { describe, expect, it } from "vitest";

import { LifeWeeksWidget } from "#/core/apps/life_plan/component/life-weeks-widget";
import { aLifePlan } from "#/core/apps/life_plan/testing/life-plan";
import { renderWithProviders } from "#/core/testing/render";
import { makeTopLevelInfo } from "#/core/testing/top-level-info";

describe("LifeWeeksWidget", () => {
  it("marks the years lived, the one being lived, and how much of life that is", async () => {
    // Born on 12 Mar 1990, and 36 on 2026-06-15.
    const { container } = renderWithProviders(
      <LifeWeeksWidget
        rightNow={DateTime.fromISO("2026-06-15T09:00:00Z")}
        timezone={"UTC" as never}
        topLevelInfo={makeTopLevelInfo()}
        geometry={{} as WidgetGeometry}
        lifePlan={aLifePlan()}
      />,
    );

    expect(await screen.findByText("36%")).toBeTruthy();
    expect(screen.getByText("lived so far")).toBeTruthy();
    // A box for each year of a hundred, with nothing in it.
    const years = Array.from(
      container.querySelectorAll<HTMLElement>(".MuiBox-root"),
    ).filter((box) => box.childElementCount === 0);
    expect(years).toHaveLength(100);
    const colorOf = (i: number) => getComputedStyle(years[i]).backgroundColor;
    expect(colorOf(0)).toBe(colorOf(35));
    expect(colorOf(36)).not.toBe(colorOf(35));
    expect(colorOf(37)).not.toBe(colorOf(36));
    expect(colorOf(37)).not.toBe(colorOf(35));
    expect(colorOf(99)).toBe(colorOf(37));
  });
});
