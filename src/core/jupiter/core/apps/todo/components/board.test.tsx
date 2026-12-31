import type { ADate, Timestamp } from "@jupiter/webapi-client";
import { AccessLevel, InboxTaskStatus } from "@jupiter/webapi-client";
import { screen, within } from "@testing-library/react";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";

import { TodoBoard } from "#/core/apps/todo/components/board";
import { todoEntriesOf } from "#/core/apps/todo/testing/todo-task";
import { ActionableTime } from "#/core/infra/actionable-time";
import { anAccessStatus } from "#/core/common/sub/access/testing/access-routes";
import { anInboxTask } from "#/core/common/sub/inbox_tasks/testing/inbox-task";
import { OnAPhone } from "#/core/testing/on-a-phone";
import { renderWithProviders } from "#/core/testing/render";
import { makeTopLevelInfo } from "#/core/testing/top-level-info";

// 2026-06-15 is a Monday; the user is in UTC.
const NOW = "2026-06-15T09:00:00Z";

const TODO = anInboxTask("1");
const BLOCKED = anInboxTask("2", { status: InboxTaskStatus.BLOCKED });
const DOING = anInboxTask("3", { status: InboxTaskStatus.IN_PROGRESS });
const DONE_TODAY = anInboxTask("4", {
  status: InboxTaskStatus.DONE,
  completed_time: "2026-06-15T08:00:00Z" as Timestamp,
});
const NOT_LATER = anInboxTask("5", {
  actionable_date: "2026-07-01" as ADate,
});
const READ_ONLY = anInboxTask("6");
const ARCHIVED_RECENTLY = anInboxTask("7", {
  archived: true,
  status: InboxTaskStatus.DONE,
  completed_time: "2026-06-13T10:00:00Z" as Timestamp,
});
const ARCHIVED_LONG_AGO = anInboxTask("8", {
  archived: true,
  status: InboxTaskStatus.DONE,
  completed_time: "2026-05-01T10:00:00Z" as Timestamp,
});

const OPEN = [TODO, BLOCKED, DOING, DONE_TODAY, NOT_LATER, READ_ONLY];
const ARCHIVED = [ARCHIVED_RECENTLY, ARCHIVED_LONG_AGO];

function board(optimistic = {}) {
  const moreInfo = todoEntriesOf([...OPEN, ...ARCHIVED]);
  moreInfo["6"] = {
    ...moreInfo["6"],
    accessStatus: anAccessStatus("1", AccessLevel.READER),
  };
  return (
    <TodoBoard
      topLevelInfo={makeTopLevelInfo()}
      inboxTasks={OPEN}
      archivedInboxTasks={ARCHIVED}
      moreInfoByRefId={moreInfo}
      optimisticUpdates={optimistic}
      actionableTime={ActionableTime.ONE_WEEK}
      onMove={vi.fn()}
    />
  );
}

function namesIn(column: string): string[] {
  return within(screen.getByTestId(`todo-board-column-${column}`))
    .queryAllByText(/^Task \d+$/u)
    .map((name) => name.textContent!);
}

function movable(refId: string): boolean {
  return document
    .querySelector(`[data-rfd-draggable-id='${refId}']`)!
    .hasAttribute("data-rfd-drag-handle-draggable-id");
}

describe("TodoBoard", () => {
  beforeEach(() => {
    vi.useFakeTimers({ toFake: ["Date"] });
    vi.setSystemTime(new Date(NOW));
  });
  afterEach(() => {
    vi.useRealTimers();
  });

  it("puts each task in its column, and the done ones by the day they were done", async () => {
    renderWithProviders(board());

    expect(await screen.findByText("To do")).toBeTruthy();
    expect(namesIn("todo").sort()).toEqual(["Task 1", "Task 2", "Task 6"]);
    expect(namesIn("doing")).toEqual(["Task 3"]);
    // An archived task done long ago is gone; one done this week stays.
    expect(namesIn("done")).toEqual(["Task 4", "Task 7"]);
    const done = screen.getByTestId("todo-board-column-done");
    expect(within(done).getByText("Today")).toBeTruthy();
    expect(within(done).getByText("Sat, Jun 13")).toBeTruthy();
    expect(
      screen.getByRole("link", { name: /Task 1/u }).getAttribute("href"),
    ).toBe("/app/workspace/apps/todos/1");
  });

  it("moves only the tasks one may write, and not archived ones", async () => {
    renderWithProviders(board());

    await screen.findByText("To do");
    expect(movable("1")).toBe(true);
    expect(movable("4")).toBe(true);
    expect(movable("6")).toBe(false);
    expect(movable("7")).toBe(false);
  });

  it("shows a task where it is being moved to before it is saved", async () => {
    renderWithProviders(
      board({ "1": { status: InboxTaskStatus.IN_PROGRESS } }),
      {},
    );

    await screen.findByText("To do");
    expect(namesIn("doing").sort()).toEqual(["Task 1", "Task 3"]);
  });

  it("shows a column at a time on a phone", async () => {
    const { user } = renderWithProviders(<OnAPhone>{board()}</OnAPhone>);

    const tabs = await screen.findAllByRole("tab");
    expect(tabs.map((tab) => tab.textContent)).toEqual([
      "To do 3",
      "Doing 1",
      "Done 2",
    ]);
    expect(screen.getByText("Task 1")).toBeTruthy();
    await user.click(tabs[2]);
    expect(await screen.findByText("Today")).toBeTruthy();
    expect(screen.getByText("Task 7")).toBeTruthy();
  });
});
