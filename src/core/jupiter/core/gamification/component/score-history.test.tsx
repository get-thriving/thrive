import { screen } from "@testing-library/react";
import { describe, expect, it } from "vitest";

import { ScoreHistory } from "#/core/gamification/component/score-history";
import { scoresAt } from "#/core/gamification/testing/score";
import { renderWithProviders } from "#/core/testing/render";

describe("ScoreHistory", () => {
  it("graphs only the periods with more than two scores to draw", () => {
    renderWithProviders(
      <ScoreHistory
        scoreHistory={{
          daily_scores: scoresAt("2026-06-13", "2026-06-14", "2026-06-15"),
          weekly_scores: scoresAt("2026-06-08", "2026-06-15"),
          monthly_scores: scoresAt(
            "2026-03-01",
            "2026-04-01",
            "2026-05-01",
            "2026-06-01",
          ),
          quarterly_scores: [],
        }}
      />,
    );

    expect(
      screen.getAllByRole("heading").map((title) => title.textContent),
    ).toEqual(["Daily Scores", "Monthly Scores"]);
  });
});
