import {
  Eisen,
  type EntityLink,
  InboxTaskStatus,
} from "@jupiter/webapi-client";
import { describe, expect, it } from "vitest";

import { kanbanMoveOf } from "#/core/common/sub/inbox_tasks/kanban-move";
import { HABIT } from "#/core/common/sub/inbox_tasks/parent-link-namespace";
import { anInboxTask } from "#/core/common/sub/inbox_tasks/testing/inbox-task";

const TODOS_TASK = anInboxTask("1", { eisen: Eisen.REGULAR });
const HABITS_TASK = anInboxTask("2", {
  eisen: Eisen.REGULAR,
  owner: `${HABIT}:5` as EntityLink,
});

describe("kanbanMoveOf", () => {
  it("moves a task one made to another box and status", () => {
    expect(
      kanbanMoveOf(TODOS_TASK, "inbox-tasks-column:urgent:in-progress"),
    ).toEqual({
      status: InboxTaskStatus.IN_PROGRESS,
      eisen: Eisen.URGENT,
      form: {
        id: "1",
        eisen: Eisen.URGENT,
        status: InboxTaskStatus.IN_PROGRESS,
      },
    });
  });

  it("leaves the box be on a board of statuses alone, and reads past a group", () => {
    expect(
      kanbanMoveOf(TODOS_TASK, "inbox-tasks-column:undefined:done:week"),
    ).toEqual({
      status: InboxTaskStatus.DONE,
      eisen: undefined,
      form: { id: "1", eisen: "no-go", status: InboxTaskStatus.DONE },
    });
  });

  it("moves a generated task to another status in its own box", () => {
    expect(
      kanbanMoveOf(HABITS_TASK, "inbox-tasks-column:regular:done"),
    ).toEqual({
      status: InboxTaskStatus.DONE,
      eisen: Eisen.REGULAR,
      form: { id: "2", eisen: "no-go", status: InboxTaskStatus.DONE },
    });
  });

  it("does not move a generated task to another box", () => {
    expect(
      kanbanMoveOf(HABITS_TASK, "inbox-tasks-column:urgent:done"),
    ).toBeNull();
  });

  it("refuses a column that is no column", () => {
    expect(() => kanbanMoveOf(TODOS_TASK, "elsewhere")).toThrow();
  });
});
