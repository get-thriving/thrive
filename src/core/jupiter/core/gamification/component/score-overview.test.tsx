import { screen } from "@testing-library/react";
import { describe, expect, it } from "vitest";

import { ScoreOverview } from "#/core/gamification/component/score-overview";
import { aScoreOverview } from "#/core/gamification/testing/score";
import { OnAPhone } from "#/core/testing/on-a-phone";
import { renderWithProviders } from "#/core/testing/render";

function rows(): string[][] {
  return (screen.getAllByRole("row") as HTMLTableRowElement[]).map((row) =>
    [...row.cells].map((cell) => cell.textContent ?? ""),
  );
}

describe("ScoreOverview", () => {
  it("tabulates the scores by period, with what made them", () => {
    renderWithProviders(<ScoreOverview scoreOverview={aScoreOverview()} />);

    expect(rows()).toEqual([
      ["Period", "Current", "Best This Quarter", "Best This Year", "Best Ever"],
      ["Daily", "12 📥 5 🌍 2", "1", "1", "20 🌍 3"],
      ["Weekly", "30 📥 9", "1", "1", "1"],
      ["Monthly", "1", "1", "1", "1"],
      ["Quarterly", "1", "N/A", "1", "1"],
      ["Yearly", "1", "N/A", "N/A", "1"],
      ["Lifetime", "400", "N/A", "N/A", "N/A"],
    ]);
  });

  it("gives only the totals on a phone", () => {
    renderWithProviders(
      <OnAPhone>
        <ScoreOverview scoreOverview={aScoreOverview()} />
      </OnAPhone>,
    );

    expect(rows()[1]).toEqual(["Daily", "12", "1", "1", "20"]);
  });
});
