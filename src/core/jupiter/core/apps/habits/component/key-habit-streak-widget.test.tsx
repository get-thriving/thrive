import type { ADate, EntityId, WidgetGeometry } from "@jupiter/webapi-client";
import {
  KeyHabitsStreaksHomeWidgetProperties,
  WidgetDimension,
} from "@jupiter/webapi-client";
import { act, screen } from "@testing-library/react";
import { DateTime } from "luxon";
import { afterEach, describe, expect, it, vi } from "vitest";

import { HabitKeyHabitStreakWidget } from "#/core/apps/habits/component/key-habit-streak-widget";
import { aHabit } from "#/core/apps/habits/testing/habit";
import type { WidgetProps } from "#/core/home/component/common";
import { renderWithProviders } from "#/core/testing/render";
import { makeTopLevelInfo } from "#/core/testing/top-level-info";

const STRETCH = aHabit("3", "Stretch");
const READ = aHabit("5", "Read");

function show(dimension: WidgetDimension, extra: Partial<WidgetProps> = {}) {
  return renderWithProviders(
    <HabitKeyHabitStreakWidget
      rightNow={DateTime.fromISO("2026-06-15T09:00:00Z")}
      timezone={"UTC" as never}
      topLevelInfo={makeTopLevelInfo()}
      geometry={{ dimension } as WidgetGeometry}
      settingsLocation="/app/workspace/home/settings/widgets/9"
      habitStreak={{
        earliestDate: "2026-06-01" as ADate,
        latestDate: "2026-06-15" as ADate,
        currentToday: "2026-06-15" as ADate,
        entries: [STRETCH, READ].map((habit) => ({
          habit,
          streakMarks: [],
          streakInactivePeriods: [],
        })),
      }}
      {...extra}
    />,
  );
}

describe("HabitKeyHabitStreakWidget", () => {
  afterEach(() => {
    vi.useRealTimers();
  });

  it("shows a habit at a time in a wide row, turning every ten seconds", async () => {
    vi.useFakeTimers({ toFake: ["setInterval", "clearInterval"] });
    show(WidgetDimension.DIM_1X3);

    const tabs = await screen.findAllByRole("tab");
    expect(tabs.map((tab) => tab.textContent)).toEqual(["Stretch", "Read"]);
    expect(tabs[0]).toHaveAttribute("aria-selected", "true");

    act(() => {
      vi.advanceTimersByTime(10_000);
    });

    expect(screen.getAllByRole("tab")[1]).toHaveAttribute(
      "aria-selected",
      "true",
    );
  });

  it("shows every habit, one under the other, in a tall one", async () => {
    show(WidgetDimension.DIM_2X1);

    expect(
      await screen.findByRole("heading", { name: "Stretch" }),
    ).toBeTruthy();
    expect(screen.getByRole("heading", { name: "Read" })).toBeTruthy();
    expect(screen.queryByRole("tab")).toBeNull();
  });

  it("shows only the habits it was set up for, in their order", async () => {
    show(WidgetDimension.DIM_2X1, {
      properties: {
        kind: KeyHabitsStreaksHomeWidgetProperties.kind.KEY_HABITS_STREAKS,
        habit_ref_ids: ["5" as EntityId],
      },
    });

    expect(await screen.findByRole("heading", { name: "Read" })).toBeTruthy();
    expect(screen.queryByRole("heading", { name: "Stretch" })).toBeNull();
  });

  it("asks to be set up when it has no habits", async () => {
    show(WidgetDimension.DIM_2X1, {
      properties: {
        kind: KeyHabitsStreaksHomeWidgetProperties.kind.KEY_HABITS_STREAKS,
        habit_ref_ids: [],
      },
    });

    expect(await screen.findByText("No Habits To Show")).toBeTruthy();
  });
});
