import type { ADate } from "@jupiter/webapi-client";
import { Difficulty, Eisen, InboxTaskStatus } from "@jupiter/webapi-client";
import { describe, expect, it } from "vitest";

import {
  INBOX_TASK_ROWS,
  InboxTaskRowFormSchema,
  inboxTaskDatesProblem,
  inboxTaskNameProblem,
  inboxTaskNoUpdateArgs,
  inboxTaskRowFields,
  inboxTaskRowUpdateArgs,
  inboxTaskRowValues,
} from "#/core/common/sub/inbox_tasks/inline-rows";
import { anInboxTask } from "#/core/common/sub/inbox_tasks/testing/inbox-task";

const update = (form: Record<string, string>) =>
  inboxTaskRowUpdateArgs("7", InboxTaskRowFormSchema.parse(form));

describe("inboxTaskRowValues", () => {
  it("shows each row of the task", () => {
    expect(
      inboxTaskRowValues(
        anInboxTask("7", {
          is_key: true,
          due_date: "2026-06-04" as ADate,
        }),
      ),
    ).toEqual({
      name: "Task 7",
      key: true,
      status: InboxTaskStatus.NOT_STARTED,
      eisen: Eisen.REGULAR,
      difficulty: Difficulty.EASY,
      dates: { actionableDate: null, dueDate: "2026-06-04" },
    });
  });
});

describe("inboxTaskRowFields", () => {
  it("posts each row as the form has it", () => {
    expect(inboxTaskRowFields.name("Call")).toEqual({ name: "Call" });
    expect(inboxTaskRowFields.key(true)).toEqual({ isKey: "true" });
    expect(inboxTaskRowFields.key(false)).toEqual({ isKey: "false" });
    expect(inboxTaskRowFields.status(InboxTaskStatus.DONE)).toEqual({
      status: InboxTaskStatus.DONE,
    });
    expect(inboxTaskRowFields.eisen(Eisen.URGENT)).toEqual({
      eisen: Eisen.URGENT,
    });
    expect(inboxTaskRowFields.difficulty(Difficulty.HARD)).toEqual({
      difficulty: Difficulty.HARD,
    });
    expect(
      inboxTaskRowFields.dates({
        actionableDate: null,
        dueDate: "2026-06-04" as ADate,
      }),
    ).toEqual({ actionableDate: "", dueDate: "2026-06-04" });
  });
});

describe("the row problems", () => {
  it("refuses an empty name, and dates that cross", () => {
    expect(inboxTaskNameProblem("  ")).toBe("A task needs a name");
    expect(inboxTaskNameProblem("Call")).toBeNull();
    expect(
      inboxTaskDatesProblem({
        actionableDate: "2026-06-05" as ADate,
        dueDate: "2026-06-04" as ADate,
      }),
    ).toBe("The actionable date is after the due date");
    expect(
      inboxTaskDatesProblem({
        actionableDate: "2026-06-04" as ADate,
        dueDate: null,
      }),
    ).toBeNull();
  });
});

describe("inboxTaskRowUpdateArgs", () => {
  it("changes only what the row posts", () => {
    expect(update({ row: "name", name: "Call" })).toEqual({
      ...inboxTaskNoUpdateArgs("7"),
      name: { should_change: true, value: "Call" },
    });
    expect(update({ row: "key", isKey: "true" }).is_key).toEqual({
      should_change: true,
      value: true,
    });
    expect(
      update({ row: "status", status: InboxTaskStatus.BLOCKED }).status,
    ).toEqual({ should_change: true, value: InboxTaskStatus.BLOCKED });
    expect(update({ row: "eisen", eisen: Eisen.URGENT }).eisen).toEqual({
      should_change: true,
      value: Eisen.URGENT,
    });
    expect(
      update({ row: "difficulty", difficulty: Difficulty.HARD }).difficulty,
    ).toEqual({ should_change: true, value: Difficulty.HARD });
  });

  it("sets both dates, an empty one cleared", () => {
    expect(
      update({ row: "dates", actionableDate: "2026-06-01", dueDate: "" }),
    ).toMatchObject({
      actionable_date: { should_change: true, value: "2026-06-01" },
      due_date: { should_change: true, value: undefined },
    });
    expect(update({ row: "dates" })).toMatchObject({
      actionable_date: { should_change: true, value: undefined },
      due_date: { should_change: true, value: undefined },
    });
  });

  it("has a row for each field of the update", () => {
    expect(INBOX_TASK_ROWS).toHaveLength(6);
  });
});
