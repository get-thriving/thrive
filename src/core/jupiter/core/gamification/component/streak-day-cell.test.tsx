import { render } from "@testing-library/react";
import { describe, expect, it } from "vitest";

import { StreakDayCell } from "#/core/gamification/component/streak-day-cell";

function cell(props: Parameters<typeof StreakDayCell>[0]) {
  const { container } = render(<StreakDayCell {...props} />);
  return container.firstElementChild as HTMLElement;
}

describe("StreakDayCell", () => {
  it("checks a day with a habit, where there is room", () => {
    expect(cell({ kind: "habit", size: 28 }).querySelector("svg")).toBeTruthy();
    expect(cell({ kind: "habit", size: 20 }).querySelector("svg")).toBeNull();
    expect(cell({ kind: "task", size: 28 }).querySelector("svg")).toBeNull();
  });

  it("outlines today, but for one that is still open", () => {
    const outline = (element: HTMLElement) =>
      getComputedStyle(element).outlineOffset;

    expect(outline(cell({ kind: "task", size: 28, isToday: true }))).toContain(
      "2px",
    );
    expect(
      outline(cell({ kind: "open", size: 28, isToday: true })),
    ).not.toContain("2px");
    expect(outline(cell({ kind: "task", size: 28 }))).not.toContain("2px");
  });
});
