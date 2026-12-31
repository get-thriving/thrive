import { render } from "@testing-library/react";
import { describe, expect, it } from "vitest";

import { HabitStreakStats } from "#/core/apps/habits/component/habit-streak-stats";
import { aRun } from "#/core/gamification/testing/streak";

function shown(streak: Parameters<typeof HabitStreakStats>[0]["streak"]) {
  const { container } = render(
    <HabitStreakStats streak={streak} today="2026-06-15" />,
  );
  return container.textContent;
}

describe("HabitStreakStats", () => {
  it("shows the run that goes on and the best one", () => {
    expect(
      shown({ current_run: aRun(3), best_run: aRun(10, "2026-05-10") }),
    ).toBe("Current3 dayssince 13 JunBest10 days1 May to 10 May");
  });

  it("shows none for a habit not kept up", () => {
    expect(shown({ current_run: null, best_run: null })).toBe(
      "Current0 daysBest0 days",
    );
  });
});
