import { render, screen } from "@testing-library/react";
import type { ReactNode } from "react";
import { describe, expect, it } from "vitest";

import { StreakOverview } from "#/core/gamification/component/streak-overview";
import { aStreak, aStreakOverview } from "#/core/gamification/testing/streak";
import { OnAPhone } from "#/core/testing/on-a-phone";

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
    expect(container.textContent).toContain("Best 41, 3 Jan to 12 Feb");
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

  it("has the two side by side on a phone, and one above the other elsewhere", () => {
    const columns = (overview: ReactNode) => {
      const { container, unmount } = render(overview);
      const grid = container.firstElementChild!.firstElementChild!;
      const value = getComputedStyle(grid).gridTemplateColumns;
      unmount();
      return value;
    };
    const both = <StreakOverview overview={aStreakOverview()} />;
    const one = (
      <StreakOverview overview={aStreakOverview({ any_habit: null })} />
    );

    expect(columns(<OnAPhone>{both}</OnAPhone>)).toMatch(/^repeat\(2,/u);
    expect(columns(<OnAPhone>{one}</OnAPhone>)).not.toMatch(/^repeat/u);
    expect(columns(both)).not.toMatch(/^repeat/u);
  });
});
