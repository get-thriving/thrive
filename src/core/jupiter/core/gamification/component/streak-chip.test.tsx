import { screen, waitFor } from "@testing-library/react";
import { describe, expect, it } from "vitest";

import { StreakChip } from "#/core/gamification/component/streak-chip";
import type { ScoreAction } from "#/core/gamification/scores";
import { aStreak, aStreakOverview } from "#/core/gamification/testing/streak";
import { renderWithProviders } from "#/core/testing/render";

describe("StreakChip", () => {
  it("leads to the page of the streaks, and says both and today's score", () => {
    renderWithProviders(
      <StreakChip overview={aStreakOverview()} todayScore={12} />,
    );

    const chip = screen.getByRole("link", {
      name: "Streak: 25 days, 5 with a habit. Score today: 12",
    });
    expect(chip.textContent).toBe("2512");
    expect(chip.getAttribute("href")).toBe("/app/workspace/gamification");
    expect(chip.querySelector("[data-state=lit]")).toBeTruthy();
  });

  it("goes out when a new day starts", () => {
    renderWithProviders(
      <StreakChip overview={aStreakOverview()} todayScore={0} phone />,
      {
        topLevelInfo: { today: "2026-06-16" },
      },
    );

    expect(
      screen.getByRole("link").querySelector("[data-state=lit]"),
    ).toBeNull();
  });

  it("says one streak where there are no habits", () => {
    renderWithProviders(
      <StreakChip
        overview={aStreakOverview({ any_task: aStreak(1), any_habit: null })}
        todayScore={0}
      />,
    );

    expect(
      screen.getByRole("link", { name: "Streak: 1 day. Score today: 0" }),
    ).toBeTruthy();
  });

  it("bounces when something is scored", async () => {
    const chip = (scoreAction?: ScoreAction) => (
      <StreakChip
        overview={aStreakOverview()}
        todayScore={12}
        scoreAction={scoreAction}
      />
    );
    const { unmount } = renderWithProviders(chip());
    expect(screen.getByRole("link").style.transform).toBe("");
    unmount();

    renderWithProviders(chip({ score: null, streak: null }));

    await waitFor(() =>
      expect(screen.getByRole("link").style.transform).toContain("scale"),
    );
    // And settles back at its own size.
    await waitFor(() =>
      expect(screen.getByRole("link").style.transform).toBe("none"),
    );
  });
});
