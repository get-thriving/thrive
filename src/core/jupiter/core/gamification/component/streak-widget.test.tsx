import type {
  UserStreakHistory,
  UserStreakOverview,
  WidgetGeometry,
} from "@jupiter/webapi-client";
import { screen } from "@testing-library/react";
import { DateTime } from "luxon";
import { describe, expect, it } from "vitest";

import { GamificationStreakWidget } from "#/core/gamification/component/streak-widget";
import {
  aStreak,
  aStreakDay,
  aStreakHistory,
  aStreakOverview,
} from "#/core/gamification/testing/streak";
import { renderWithProviders } from "#/core/testing/render";
import { makeTopLevelInfo } from "#/core/testing/top-level-info";

function show(overview: UserStreakOverview, history: UserStreakHistory) {
  return renderWithProviders(
    <GamificationStreakWidget
      rightNow={DateTime.fromISO("2026-06-17T09:00:00Z")}
      timezone={"UTC" as never}
      topLevelInfo={makeTopLevelInfo()}
      geometry={{} as WidgetGeometry}
      streakOverview={overview}
      streakHistory={history}
    />,
  );
}

describe("GamificationStreakWidget", () => {
  it("shows both streaks, their bests, the week and what today can do", () => {
    const history = aStreakHistory("2026-06-17");
    history.days[history.days.length - 2] = aStreakDay("2026-06-16", 1);

    const { container } = show(
      aStreakOverview({
        today: "2026-06-17",
        any_task: aStreak(24, false),
        any_habit: aStreak(4, false, { best_run: null }),
      }),
      history,
    );

    expect(screen.getByText("Streak")).toBeTruthy();
    expect(screen.getByText("24")).toBeTruthy();
    expect(container.textContent).toContain("4 with a habit");
    expect(screen.getByText("best 41")).toBeTruthy();
    expect(screen.getByText("habit best 0")).toBeTruthy();
    expect(
      screen.getByText("Keep it going! Finish any task today to make it 25."),
    ).toBeTruthy();
    expect(
      screen.getByRole("img", {
        name: "This week: Monday done, Tuesday a task done, no habit, Wednesday nothing done yet",
      }),
    ).toBeTruthy();
    expect(container.querySelectorAll("[data-kind=future]")).toHaveLength(4);
  });

  it("leaves habits out where there are none", () => {
    const { container } = show(
      aStreakOverview({
        any_task: aStreak(0, false, { best_run: null }),
        any_habit: null,
      }),
      aStreakHistory(),
    );

    expect(container.textContent).not.toContain("habit");
    expect(screen.getByText("best 0")).toBeTruthy();
  });
});
