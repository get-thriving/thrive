import { render, screen } from "@testing-library/react";
import { describe, expect, it } from "vitest";

import { StreakHistory } from "#/core/gamification/component/streak-history";
import {
  aStreakHistory,
  aStreakOverview,
} from "#/core/gamification/testing/streak";

describe("StreakHistory", () => {
  it("shows a column for each week, and the month where it starts", () => {
    render(
      <StreakHistory overview={aStreakOverview()} history={aStreakHistory()} />,
    );

    const calendar = screen.getByRole("img", {
      name: "Last 13 weeks: something done on 84 days of 85",
    });
    expect(calendar.querySelectorAll("[data-kind]")).toHaveLength(85);
    expect(
      ["Mar", "Apr", "May", "Jun"].map(
        (month) => screen.getAllByText(month).length,
      ),
    ).toEqual([1, 1, 1, 1]);
    expect(screen.getByTitle("15 June").firstElementChild).toHaveProperty(
      "dataset.kind",
      "open",
    );
    expect(screen.getByText("Habit done")).toBeTruthy();
  });
});
