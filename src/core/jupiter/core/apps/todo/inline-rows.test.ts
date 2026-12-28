import type { ADate, EntityId } from "@jupiter/webapi-client";
import {
  Difficulty,
  Eisen,
  InboxTaskStatus,
  Schedulability,
} from "@jupiter/webapi-client";
import { describe, expect, it } from "vitest";

import type { TodoTaskRowForm } from "#/core/apps/todo/inline-rows";
import {
  TODO_TASK_ROWS,
  TodoTaskRowFormSchema,
  todoTaskDatesProblem,
  todoTaskNameProblem,
  todoTaskRowFields,
  todoTaskRowUpdateArgs,
  todoTaskRowValues,
} from "#/core/apps/todo/inline-rows";
import { aTodoTask } from "#/core/apps/todo/testing/todo-task";
import { anInboxTask } from "#/core/common/sub/inbox_tasks/testing/inbox-task";

function changed(form: TodoTaskRowForm): string[] {
  return Object.entries(todoTaskRowUpdateArgs("4", form))
    .filter(
      ([, value]) =>
        typeof value === "object" &&
        value !== null &&
        (value as { should_change: boolean }).should_change,
    )
    .map(([key]) => key)
    .sort();
}

describe("todoTaskRowValues", () => {
  it("reads each row off the todo and its inbox task", () => {
    const values = todoTaskRowValues(
      aTodoTask("4", {
        aspect_ref_id: "2" as EntityId,
        goal_ref_id: "7" as EntityId,
        scheduling_params: {
          schedulability: Schedulability.SCHEDULABLE,
          event_duration_mins: 30,
          event_count: 2,
        },
      }),
      anInboxTask("40", {
        is_key: true,
        eisen: Eisen.URGENT,
        due_date: "2026-06-04" as ADate,
      }),
    );

    expect(values).toEqual({
      name: "Task 40",
      status: InboxTaskStatus.NOT_STARTED,
      key: true,
      lifePlan: { aspect: "2", chapter: null, goal: "7" },
      eisen: Eisen.URGENT,
      difficulty: Difficulty.EASY,
      dates: { actionableDate: null, dueDate: "2026-06-04" },
      calendar: {
        schedulability: Schedulability.SCHEDULABLE,
        eventDurationMins: 30,
        eventCount: 2,
      },
    });
  });

  it("has no length or count for what is never scheduled", () => {
    expect(
      todoTaskRowValues(aTodoTask("4"), anInboxTask("40")).calendar,
    ).toEqual({
      schedulability: Schedulability.NOT_SCHEDULABLE,
      eventDurationMins: null,
      eventCount: null,
    });
  });
});

describe("todoTaskRowFields", () => {
  it("posts what is not there as empty", () => {
    expect(todoTaskRowFields.key(false)).toEqual({ isKey: "false" });
    expect(
      todoTaskRowFields.lifePlan({ aspect: "2", chapter: null, goal: null }),
    ).toEqual({ aspect: "2", chapter: "", goal: "" });
    expect(
      todoTaskRowFields.dates({ actionableDate: null, dueDate: null }),
    ).toEqual({ actionableDate: "", dueDate: "" });
    expect(
      todoTaskRowFields.calendar({
        schedulability: Schedulability.NOT_SCHEDULABLE,
        eventDurationMins: null,
        eventCount: null,
      }),
    ).toEqual({
      schedulability: Schedulability.NOT_SCHEDULABLE,
      schedulingEventDurationMins: "",
      schedulingEventCount: "",
    });
  });

  it("is read back by the form schema, for every row", () => {
    const posted: Record<string, Record<string, string>> = {
      name: todoTaskRowFields.name("Write"),
      status: todoTaskRowFields.status(InboxTaskStatus.DONE),
      key: todoTaskRowFields.key(true),
      "life-plan": todoTaskRowFields.lifePlan({
        aspect: "2",
        chapter: "5",
        goal: null,
      }),
      eisen: todoTaskRowFields.eisen(Eisen.IMPORTANT),
      difficulty: todoTaskRowFields.difficulty(Difficulty.HARD),
      dates: todoTaskRowFields.dates({
        actionableDate: "2026-06-01" as ADate,
        dueDate: null,
      }),
      calendar: todoTaskRowFields.calendar({
        schedulability: Schedulability.SCHEDULABLE,
        eventDurationMins: 30,
        eventCount: 1,
      }),
    };

    for (const row of TODO_TASK_ROWS) {
      expect(
        TodoTaskRowFormSchema.safeParse({ row, ...posted[row] }).success,
      ).toBe(true);
    }
  });
});

describe("the problems held back before a save", () => {
  it("wants a name", () => {
    expect(todoTaskNameProblem("  ")).toBe("A todo needs a name");
    expect(todoTaskNameProblem("Write")).toBeNull();
  });

  it("wants it actionable no later than it is due", () => {
    expect(
      todoTaskDatesProblem({
        actionableDate: "2026-06-05" as ADate,
        dueDate: "2026-06-04" as ADate,
      }),
    ).toBe("The actionable date is after the due date");
    expect(
      todoTaskDatesProblem({
        actionableDate: "2026-06-04" as ADate,
        dueDate: "2026-06-04" as ADate,
      }),
    ).toBeNull();
    expect(
      todoTaskDatesProblem({
        actionableDate: "2026-06-05" as ADate,
        dueDate: null,
      }),
    ).toBeNull();
  });
});

describe("todoTaskRowUpdateArgs", () => {
  it.each<[TodoTaskRowForm, string[]]>([
    [{ row: "name", name: "Write" }, ["name"]],
    [{ row: "status", status: InboxTaskStatus.DONE }, ["status"]],
    [{ row: "key", isKey: "true" }, ["is_key"]],
    [
      { row: "life-plan", aspect: "2", chapter: "", goal: "" },
      ["aspect_ref_id", "chapter_ref_id", "goal_ref_id"],
    ],
    [{ row: "eisen", eisen: Eisen.URGENT }, ["eisen"]],
    [{ row: "difficulty", difficulty: Difficulty.HARD }, ["difficulty"]],
    [
      { row: "dates", actionableDate: "", dueDate: "2026-06-04" },
      ["actionable_date", "due_date"],
    ],
    [
      { row: "calendar", schedulability: Schedulability.NOT_SCHEDULABLE },
      [
        "schedulability",
        "scheduling_event_count",
        "scheduling_event_duration_mins",
      ],
    ],
  ])("changes only what %o posts", (form, fields) => {
    expect(changed(form)).toEqual(fields);
  });

  it("clears the chapter and goal posted empty, and the dates", () => {
    expect(
      todoTaskRowUpdateArgs("4", {
        row: "life-plan",
        aspect: "2",
        chapter: "",
        goal: "7",
      }),
    ).toMatchObject({
      aspect_ref_id: { should_change: true, value: "2" },
      chapter_ref_id: { should_change: true, value: undefined },
      goal_ref_id: { should_change: true, value: "7" },
    });
    expect(
      todoTaskRowUpdateArgs("4", { row: "dates", dueDate: "2026-06-04" }),
    ).toMatchObject({
      actionable_date: { should_change: true, value: null },
      due_date: { should_change: true, value: "2026-06-04" },
    });
  });

  it("turns the key flag posted back into a boolean", () => {
    expect(
      todoTaskRowUpdateArgs("4", { row: "key", isKey: "false" }).is_key,
    ).toEqual({ should_change: true, value: false });
  });
});
