import { render, screen } from "@testing-library/react";
import { describe, expect, it } from "vitest";

import { StreakOverview } from "#/core/gamification/component/streak-overview";
import { aStreak, aStreakOverview } from "#/core/gamification/testing/streak";

function layers(container: HTMLElement) {
  return [...container.querySelectorAll("path")].map((p) => p.dataset.state);
}

describe("StreakOverview", () => {
  it("shows each streak with its layer of the flame and its best", () => {
    const { container } = render(
      <StreakOverview
        overview={aStreakOverview({
          any_habit: aStreak(0, false, { best_run: null }),
        })}
      />,
    );

    expect(screen.getByText("Any task")).toBeTruthy();
    expect(screen.getByText("Any habit")).toBeTruthy();
    expect(screen.getByText("Best 41, 3 Jan to 12 Feb")).toBeTruthy();
    expect(screen.getByText("No days yet")).toBeTruthy();
    expect(layers(container)).toEqual(["lit", "off", "off", "open"]);
  });

  it("shows the whole flame for tasks where there are no habits", () => {
    const { container } = render(
      <StreakOverview overview={aStreakOverview({ any_habit: null })} />,
    );

    expect(screen.queryByText("Any habit")).toBeNull();
    expect(layers(container)).toEqual(["lit", "lit"]);
  });
});
