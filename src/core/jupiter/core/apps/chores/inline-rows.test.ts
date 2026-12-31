import type {
  ADate,
  ChoreName,
  EntityId,
  RecurringTaskSkipRule,
} from "@jupiter/webapi-client";
import {
  Difficulty,
  Eisen,
  RecurringTaskPeriod,
  Schedulability,
} from "@jupiter/webapi-client";
import { describe, expect, it } from "vitest";

import type { ChoreRowForm } from "#/core/apps/chores/inline-rows";
import {
  CHORE_ROWS,
  ChoreRowFormSchema,
  SYNCED_CHORE_ROWS,
  choreDatesProblem,
  choreNameProblem,
  choreRowFields,
  choreRowUpdateArgs,
  choreRowValues,
} from "#/core/apps/chores/inline-rows";
import { aChore, aChoreOf } from "#/core/apps/chores/testing/chore";

const CHORE = aChoreOf("7", "Water the plants", RecurringTaskPeriod.WEEKLY, {
  is_key: true,
  must_do: true,
  chapter_ref_id: "3" as EntityId,
  stack_ref_id: "s1" as EntityId,
  end_at_date: "2026-12-31" as ADate,
});

describe("choreRowValues", () => {
  it("shows each row's part of the chore", () => {
    const values = choreRowValues({
      ...CHORE,
      gen_params: {
        ...CHORE.gen_params,
        actionable_from_day: 2,
        due_at_day: 5,
        skip_rule: "even" as RecurringTaskSkipRule,
      },
    });

    expect(values).toEqual({
      name: "Water the plants",
      key: true,
      suspended: false,
      mustDo: true,
      lifePlan: { aspect: "1", chapter: "3", goal: null },
      stack: "s1",
      eisen: Eisen.REGULAR,
      difficulty: Difficulty.EASY,
      window: {
        actionableFromDay: 2,
        actionableFromMonth: null,
        dueAtDay: 5,
        dueAtMonth: null,
      },
      skipRule: "even",
      calendar: {
        schedulability: Schedulability.NOT_SCHEDULABLE,
        eventDurationMins: null,
        eventCount: null,
      },
      dates: { start: "2026-06-01", end: "2026-12-31" },
    });
  });

  it("shows what is not set as empty", () => {
    const values = choreRowValues(aChore("8", "Feed the cat"));

    expect(values.stack).toBeNull();
    expect(values.skipRule).toBe("");
    expect(values.dates.end).toBe("");
  });
});

describe("choreRowFields", () => {
  it("posts each row's values as the form has them", () => {
    expect(choreRowFields.name("Jog")).toEqual({ name: "Jog" });
    expect(choreRowFields.key(false)).toEqual({ isKey: "false" });
    expect(choreRowFields.suspended(true)).toEqual({ suspended: "true" });
    expect(choreRowFields.mustDo(true)).toEqual({ mustDo: "true" });
    expect(
      choreRowFields.lifePlan({ aspect: "1", chapter: null, goal: "4" }),
    ).toEqual({ aspect: "1", chapter: "", goal: "4" });
    expect(choreRowFields.stack(null)).toEqual({ stack: "" });
    expect(choreRowFields.eisen(Eisen.URGENT)).toEqual({ eisen: Eisen.URGENT });
    expect(choreRowFields.difficulty(Difficulty.HARD)).toEqual({
      difficulty: Difficulty.HARD,
    });
    expect(
      choreRowFields.window({
        actionableFromDay: 2,
        actionableFromMonth: null,
        dueAtDay: null,
        dueAtMonth: 3,
      }),
    ).toEqual({
      actionableFromDay: "2",
      actionableFromMonth: "",
      dueAtDay: "",
      dueAtMonth: "3",
    });
    expect(choreRowFields.skipRule("odd")).toEqual({ skipRule: "odd" });
    expect(
      choreRowFields.calendar({
        schedulability: Schedulability.SCHEDULABLE,
        eventDurationMins: 30,
        eventCount: null,
      }),
    ).toEqual({
      schedulability: Schedulability.SCHEDULABLE,
      schedulingEventDurationMins: "30",
      schedulingEventCount: "",
    });
    expect(choreRowFields.dates({ start: "2026-06-01", end: "" })).toEqual({
      startAtDate: "2026-06-01",
      endAtDate: "",
    });
  });
});

describe("the rows the tasks follow", () => {
  it("are those whose fields the inbox tasks copy", () => {
    expect(CHORE_ROWS.filter((row) => SYNCED_CHORE_ROWS.has(row))).toEqual([
      "name",
      "key",
      "eisen",
      "difficulty",
      "window",
      "skip-rule",
    ]);
  });
});

describe("the problems held back before a save", () => {
  it("is an empty name", () => {
    expect(choreNameProblem("  ")).toBe("A chore needs a name");
    expect(choreNameProblem("Jog")).toBeNull();
  });

  it.each([
    ["2026-06-01", "", null],
    ["2026-06-01", "2026-06-02", null],
    ["", "", "A chore needs a start date"],
    ["2026-06-01", "2026-06-01", "The end must come after the start"],
    ["2026-06-02", "2026-06-01", "The end must come after the start"],
  ])("for dates from %j to %j is %j", (start, end, problem) => {
    expect(choreDatesProblem({ start, end })).toBe(problem);
  });
});

describe("choreRowUpdateArgs", () => {
  const changed = (form: Record<string, string>) => {
    const args = choreRowUpdateArgs(
      "7",
      ChoreRowFormSchema.parse(form) as ChoreRowForm,
    );
    return Object.fromEntries(
      Object.entries(args).filter(
        ([field, action]) =>
          field !== "ref_id" &&
          (action as { should_change: boolean }).should_change,
      ),
    );
  };

  it("changes only the chore's ref and the row's fields", () => {
    const args = choreRowUpdateArgs("7", { row: "name", name: "Jog" });

    expect(args.ref_id).toBe("7");
    expect(changed({ row: "name", name: "Jog" })).toEqual({
      name: { should_change: true, value: "Jog" as ChoreName },
    });
  });

  it.each([
    [
      { row: "key", isKey: "true" },
      { is_key: { should_change: true, value: true } },
    ],
    [
      { row: "suspended", suspended: "false" },
      { suspended: { should_change: true, value: false } },
    ],
    [
      { row: "must-do", mustDo: "true" },
      { must_do: { should_change: true, value: true } },
    ],
    [
      { row: "life-plan", aspect: "2", chapter: "", goal: "9" },
      {
        aspect_ref_id: { should_change: true, value: "2" },
        chapter_ref_id: { should_change: true, value: null },
        goal_ref_id: { should_change: true, value: "9" },
      },
    ],
    [
      { row: "stack", stack: "" },
      { stack_ref_id: { should_change: true, value: null } },
    ],
    [
      { row: "stack", stack: "s2" },
      { stack_ref_id: { should_change: true, value: "s2" } },
    ],
    [
      { row: "eisen", eisen: Eisen.URGENT },
      { eisen: { should_change: true, value: Eisen.URGENT } },
    ],
    [
      { row: "difficulty", difficulty: Difficulty.HARD },
      { difficulty: { should_change: true, value: Difficulty.HARD } },
    ],
    [
      {
        row: "window",
        actionableFromDay: "2",
        actionableFromMonth: "",
        dueAtDay: "5",
      },
      {
        actionable_from_day: { should_change: true, value: 2 },
        actionable_from_month: { should_change: true, value: null },
        due_at_day: { should_change: true, value: 5 },
        due_at_month: { should_change: true, value: null },
      },
    ],
    [
      { row: "skip-rule", skipRule: "" },
      { skip_rule: { should_change: true, value: null } },
    ],
    [
      { row: "skip-rule", skipRule: "odd" },
      { skip_rule: { should_change: true, value: "odd" } },
    ],
    [
      { row: "dates", startAtDate: "2026-06-01", endAtDate: "" },
      {
        start_at_date: { should_change: true, value: "2026-06-01" },
        end_at_date: { should_change: true, value: null },
      },
    ],
    [
      { row: "dates", startAtDate: "2026-06-01", endAtDate: "2026-07-01" },
      {
        start_at_date: { should_change: true, value: "2026-06-01" },
        end_at_date: { should_change: true, value: "2026-07-01" },
      },
    ],
  ])("for %j changes %j", (form, expected) => {
    expect(changed(form)).toEqual(expected);
  });

  it("changes the calendar's fields together", () => {
    expect(
      Object.keys(
        changed({
          row: "calendar",
          schedulability: Schedulability.SCHEDULABLE,
          schedulingEventDurationMins: "30",
          schedulingEventCount: "",
        }),
      ),
    ).toEqual(expect.arrayContaining(["schedulability"]));
  });
});
