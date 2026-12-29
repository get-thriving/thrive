import { render } from "@testing-library/react";
import { describe, expect, it } from "vitest";

import { StreakLegend } from "#/core/gamification/component/streak-legend";

function legend(withHabits: boolean) {
  const { container } = render(<StreakLegend withHabits={withHabits} />);
  return [...container.querySelectorAll("span")].map((s) => s.textContent);
}

describe("StreakLegend", () => {
  it("tells habits and tasks apart, if there are habits", () => {
    expect(legend(true)).toEqual([
      "Habit done",
      "Task done",
      "Vacation",
      "Missed",
    ]);
    expect(legend(false)).toEqual(["Task done", "Vacation", "Missed"]);
  });
});
