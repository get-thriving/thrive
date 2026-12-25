import type { ADate, InboxTask, WidgetGeometry } from "@jupiter/webapi-client";
import { InboxTaskStatus, RecurringTaskPeriod } from "@jupiter/webapi-client";
import { screen } from "@testing-library/react";
import { DateTime } from "luxon";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";

import { HabitInboxTasksWidget } from "#/core/apps/habits/component/inbox-tasks-widget";
import { aHabitTask, habitEntriesOf } from "#/core/apps/habits/testing/habit";
import { anInboxTask } from "#/core/common/sub/inbox_tasks/testing/inbox-task";
import { renderWithProviders } from "#/core/testing/render";
import { makeTopLevelInfo } from "#/core/testing/top-level-info";

const { DAILY, WEEKLY, MONTHLY } = RecurringTaskPeriod;

function show(
  tasks: InboxTask[],
  periods: Record<string, RecurringTaskPeriod>,
) {
  return renderWithProviders(
    <HabitInboxTasksWidget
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

describe("HabitInboxTasksWidget", () => {
  beforeEach(() => {
    vi.useFakeTimers({ toFake: ["Date"] });
    vi.setSystemTime(new Date("2026-06-15T09:00:00Z"));
  });
  afterEach(() => {
    vi.useRealTimers();
  });

  it("shows the daily habits due today, and the weekly ones due this week", async () => {
    show(
      [
        aHabitTask("1", { due_date: "2026-06-15" as ADate }),
        aHabitTask("2", { due_date: "2026-06-21" as ADate }),
        aHabitTask("3", { due_date: "2026-06-30" as ADate }),
        aHabitTask("4", {
          due_date: "2026-06-15" as ADate,
          status: InboxTaskStatus.DONE,
        }),
        anInboxTask("5", { due_date: "2026-06-15" as ADate }),
      ],
      { "1": DAILY, "2": WEEKLY, "3": MONTHLY, "4": DAILY },
    );

    expect(await screen.findByText("Due Today")).toBeTruthy();
    expect(screen.getByText("Due This Week")).toBeTruthy();
    expect(screen.getByText("Task 1")).toBeTruthy();
    expect(screen.getByText("Task 2")).toBeTruthy();
    expect(screen.queryByText("Task 3")).toBeNull();
    expect(screen.queryByText("Task 4")).toBeNull();
    expect(screen.queryByText("Task 5")).toBeNull();
  });

  it("offers a new habit when there is nothing to do", async () => {
    show([], {});

    expect(
      (await screen.findByRole("link", { name: /New Habit/u })).getAttribute(
        "href",
      ),
    ).toBe("/app/workspace/apps/habits/habits/new");
  });
});
