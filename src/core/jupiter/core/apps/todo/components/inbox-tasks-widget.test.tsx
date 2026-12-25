import type { ADate, InboxTask, WidgetGeometry } from "@jupiter/webapi-client";
import { InboxTaskStatus } from "@jupiter/webapi-client";
import { screen, within } from "@testing-library/react";
import { DateTime } from "luxon";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";

import { TodoInboxTasksWidget } from "#/core/apps/todo/components/inbox-tasks-widget";
import { todoEntriesOf } from "#/core/apps/todo/testing/todo-task";
import { anInboxTask } from "#/core/common/sub/inbox_tasks/testing/inbox-task";
import { renderWithProviders } from "#/core/testing/render";
import { makeTopLevelInfo } from "#/core/testing/top-level-info";

function show(tasks: InboxTask[]) {
  return renderWithProviders(
    <TodoInboxTasksWidget
      rightNow={DateTime.fromISO("2026-06-15T09:00:00Z")}
      timezone={"UTC" as never}
      topLevelInfo={makeTopLevelInfo()}
      geometry={{} as WidgetGeometry}
      todoTasks={{
        todoInboxTasks: tasks,
        todoEntriesByRefId: todoEntriesOf(tasks),
        optimisticUpdates: {},
        onCardMarkDone: vi.fn(),
        onCardMarkNotDone: vi.fn(),
      }}
    />,
  );
}

function due(refId: string, dueDate: string | null, overrides = {}) {
  return anInboxTask(refId, {
    due_date: (dueDate ?? undefined) as ADate | undefined,
    ...overrides,
  });
}

function namesIn(label: string): string[] {
  const stack = screen
    .getByText(label)
    .closest(".MuiBox-root, section, div")!.parentElement!;
  return within(stack)
    .queryAllByText(/^Task \d+$/u)
    .map((name) => name.textContent!);
}

describe("TodoInboxTasksWidget", () => {
  beforeEach(() => {
    vi.useFakeTimers({ toFake: ["Date"] });
    vi.setSystemTime(new Date("2026-06-15T09:00:00Z"));
  });
  afterEach(() => {
    vi.useRealTimers();
  });

  it("sorts what is to do by when it is due", async () => {
    // 2026-06-15 is a Monday.
    show([
      due("1", "2026-06-15"),
      due("2", "2026-06-10"),
      due("3", "2026-06-18"),
      due("4", "2026-06-25"),
      due("5", "2026-07-10"),
      due("6", null),
    ]);

    expect(await screen.findByText("Due Today")).toBeTruthy();
    expect(namesIn("Due Today").sort()).toEqual(["Task 1", "Task 2"]);
    expect(namesIn("Due This Week")).toEqual(["Task 3"]);
    expect(namesIn("Due This Month")).toEqual(["Task 4"]);
    expect(namesIn("Due Later").sort()).toEqual(["Task 5", "Task 6"]);
    expect(
      screen.getByRole("link", { name: /Task 3/u }).getAttribute("href"),
    ).toBe("/app/workspace/apps/todos/3");
  });

  it("leaves out what is finished, and what is not actionable yet", async () => {
    show([
      due("1", "2026-06-15", { status: InboxTaskStatus.DONE }),
      due("2", "2026-06-15", { status: InboxTaskStatus.NOT_DONE }),
      due("3", "2026-06-15", { actionable_date: "2026-07-01" as ADate }),
      due("4", "2026-06-15", { status: InboxTaskStatus.BLOCKED }),
    ]);

    expect(await screen.findByText("Task 4")).toBeTruthy();
    expect(screen.queryByText("Task 1")).toBeNull();
    expect(screen.queryByText("Task 2")).toBeNull();
    expect(screen.queryByText("Task 3")).toBeNull();
  });

  it("offers a new todo when there is nothing to do", async () => {
    show([]);

    expect(
      (
        await screen.findByRole("link", { name: /New Todo Task/u })
      ).getAttribute("href"),
    ).toBe("/app/workspace/apps/todos/new");
  });
});
