import type { ADate, InboxTask, WidgetGeometry } from "@jupiter/webapi-client";
import { RecurringTaskPeriod } from "@jupiter/webapi-client";
import { screen } from "@testing-library/react";
import { DateTime } from "luxon";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";

import { HabitRandomWidget } from "#/core/apps/habits/component/random-widget";
import { aHabitTask, habitEntriesOf } from "#/core/apps/habits/testing/habit";
import { renderWithProviders } from "#/core/testing/render";
import { makeTopLevelInfo } from "#/core/testing/top-level-info";

const { DAILY, WEEKLY, YEARLY } = RecurringTaskPeriod;

function show(
  tasks: InboxTask[],
  periods: Record<string, RecurringTaskPeriod>,
) {
  return renderWithProviders(
    <HabitRandomWidget
      rightNow={DateTime.fromISO("2026-06-15T09:00:00Z")}
      timezone={"UTC" as never}
      topLevelInfo={makeTopLevelInfo()}
      geometry={{} as WidgetGeometry}
      habitTasks={{
        habits: [],
        habitInboxTasks: tasks,
        habitEntriesByRefId: habitEntriesOf(periods),
        optimisticUpdates: {},
        onCardMarkDone: vi.fn(),
        onCardMarkNotDone: vi.fn(),
      }}
    />,
  );
}

describe("HabitRandomWidget", () => {
  beforeEach(() => {
    vi.useFakeTimers({ toFake: ["Date"] });
    vi.setSystemTime(new Date("2026-06-15T09:00:00Z"));
  });
  afterEach(() => {
    vi.useRealTimers();
  });

  it("picks one of the habits due this month, the same one all day", async () => {
    const tasks = [
      aHabitTask("1", { due_date: "2026-06-15" as ADate }),
      aHabitTask("2", { due_date: "2026-06-20" as ADate }),
      aHabitTask("3", { due_date: "2026-06-20" as ADate }),
    ];
    const periods = { "1": DAILY, "2": WEEKLY, "3": YEARLY };
    const { unmount } = show(tasks, periods);

    expect(await screen.findByText("Do A Random Habit")).toBeTruthy();
    const first = screen.getByText(/^Task [12]$/u).textContent;
    expect(screen.queryByText("Task 3")).toBeNull();
    unmount();

    show(tasks, periods);
    expect(await screen.findByText(first!)).toBeTruthy();
  });

  it("offers a new habit when there is nothing to do", async () => {
    show([], {});

    expect(
      await screen.findByRole("link", { name: /New Habit/u }),
    ).toBeTruthy();
  });
});
