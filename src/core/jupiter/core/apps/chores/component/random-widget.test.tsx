import type { ADate, InboxTask, WidgetGeometry } from "@jupiter/webapi-client";
import { RecurringTaskPeriod } from "@jupiter/webapi-client";
import { screen } from "@testing-library/react";
import { DateTime } from "luxon";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";

import { ChoreRandomWidget } from "#/core/apps/chores/component/random-widget";
import { aChoreTask, choreEntriesOf } from "#/core/apps/chores/testing/chore";
import { renderWithProviders } from "#/core/testing/render";
import { makeTopLevelInfo } from "#/core/testing/top-level-info";

const { DAILY, WEEKLY, YEARLY } = RecurringTaskPeriod;

function show(
  tasks: InboxTask[],
  periods: Record<string, RecurringTaskPeriod>,
) {
  return renderWithProviders(
    <ChoreRandomWidget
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

describe("ChoreRandomWidget", () => {
  beforeEach(() => {
    vi.useFakeTimers({ toFake: ["Date"] });
    vi.setSystemTime(new Date("2026-06-15T09:00:00Z"));
  });
  afterEach(() => {
    vi.useRealTimers();
  });

  it("picks one of the chores due this month, the same one all day", async () => {
    const tasks = [
      aChoreTask("1", { due_date: "2026-06-15" as ADate }),
      aChoreTask("2", { due_date: "2026-06-20" as ADate }),
      aChoreTask("3", { due_date: "2026-06-20" as ADate }),
    ];
    const periods = { "1": DAILY, "2": WEEKLY, "3": YEARLY };
    const { unmount } = show(tasks, periods);

    expect(await screen.findByText("Do A Random Chore")).toBeTruthy();
    const first = screen.getByText(/^Task [12]$/u).textContent;
    expect(screen.queryByText("Task 3")).toBeNull();
    unmount();

    show(tasks, periods);
    expect(await screen.findByText(first!)).toBeTruthy();
  });

  it("offers a new chore when there is nothing to do", async () => {
    show([], {});

    expect(
      await screen.findByRole("link", { name: /New Chore/u }),
    ).toBeTruthy();
  });
});
