import { screen } from "@testing-library/react";
import { describe, expect, it } from "vitest";

import { StreakChip } from "#/core/gamification/component/streak-chip";
import { aStreak, aStreakOverview } from "#/core/gamification/testing/streak";
import { renderWithProviders } from "#/core/testing/render";

describe("StreakChip", () => {
  it("leads to the page of the streaks, and says both", () => {
    renderWithProviders(<StreakChip overview={aStreakOverview()} />);

    const chip = screen.getByRole("link", {
      name: "Streak: 25 days, 5 with a habit",
    });
    expect(chip.textContent).toBe("25");
    expect(chip.getAttribute("href")).toBe("/app/workspace/gamification");
    expect(chip.querySelector("[data-state=lit]")).toBeTruthy();
  });

  it("goes out when a new day starts", () => {
    renderWithProviders(<StreakChip overview={aStreakOverview()} phone />, {
      topLevelInfo: { today: "2026-06-16" },
    });

    expect(
      screen.getByRole("link").querySelector("[data-state=lit]"),
    ).toBeNull();
  });

  it("says one streak where there are no habits", () => {
    renderWithProviders(
      <StreakChip
        overview={aStreakOverview({ any_task: aStreak(1), any_habit: null })}
      />,
    );

    expect(screen.getByRole("link", { name: "Streak: 1 day" })).toBeTruthy();
  });
});
