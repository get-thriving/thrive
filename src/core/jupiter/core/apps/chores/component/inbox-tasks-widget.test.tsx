import type { ADate, InboxTask, WidgetGeometry } from "@jupiter/webapi-client";
import { InboxTaskStatus, RecurringTaskPeriod } from "@jupiter/webapi-client";
import { screen } from "@testing-library/react";
import { DateTime } from "luxon";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";

import { ChoreInboxTasksWidget } from "#/core/apps/chores/component/inbox-tasks-widget";
import { aChoreTask, choreEntriesOf } from "#/core/apps/chores/testing/chore";
import { anInboxTask } from "#/core/common/sub/inbox_tasks/testing/inbox-task";
import { renderWithProviders } from "#/core/testing/render";
import { makeTopLevelInfo } from "#/core/testing/top-level-info";

const { DAILY, WEEKLY, MONTHLY } = RecurringTaskPeriod;

function show(
  tasks: InboxTask[],
  periods: Record<string, RecurringTaskPeriod>,
) {
  return renderWithProviders(
    <ChoreInboxTasksWidget
      rightNow={DateTime.fromISO("2026-06-15T09:00:00Z")}
      timezone={"UTC" as never}
      topLevelInfo={makeTopLevelInfo()}
      geometry={{} as WidgetGeometry}
      choreTasks={{
        choreInboxTasks: tasks,
        choreEntriesByRefId: choreEntriesOf(periods),
        optimisticUpdates: {},
        onCardMarkDone: vi.fn(),
        onCardMarkNotDone: vi.fn(),
      }}
    />,
  );
}

describe("ChoreInboxTasksWidget", () => {
  beforeEach(() => {
    vi.useFakeTimers({ toFake: ["Date"] });
    vi.setSystemTime(new Date("2026-06-15T09:00:00Z"));
  });
  afterEach(() => {
    vi.useRealTimers();
  });

  it("shows the daily chores due today, and the weekly ones due this week", async () => {
    show(
      [
        aChoreTask("1", { due_date: "2026-06-15" as ADate }),
        aChoreTask("2", { due_date: "2026-06-21" as ADate }),
        aChoreTask("3", { due_date: "2026-06-30" as ADate }),
        aChoreTask("4", {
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

  it("offers a new chore when there is nothing to do", async () => {
    show([], {});

    expect(
      (await screen.findByRole("link", { name: /New Chore/u })).getAttribute(
        "href",
      ),
    ).toBe("/app/workspace/apps/chores/chores/new");
  });
});
