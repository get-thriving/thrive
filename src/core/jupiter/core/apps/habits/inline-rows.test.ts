import type {
  EntityId,
  HabitName,
  RecurringTaskSkipRule,
} from "@jupiter/webapi-client";
import {
  Difficulty,
  Eisen,
  HabitRepeatsStrategy,
  RecurringTaskPeriod,
  Schedulability,
} from "@jupiter/webapi-client";
import { describe, expect, it } from "vitest";

import type { HabitRowForm } from "#/core/apps/habits/inline-rows";
import {
  HABIT_ROWS,
  HabitRowFormSchema,
  SYNCED_HABIT_ROWS,
  habitNameProblem,
  habitRepeatsProblem,
  habitRowFields,
  habitRowUpdateArgs,
  habitRowValues,
  habitSkipRuleProblem,
} from "#/core/apps/habits/inline-rows";
import { aHabitOf } from "#/core/apps/habits/testing/habit";

const HABIT = aHabitOf("7", "Run", RecurringTaskPeriod.WEEKLY, {
  is_key: true,
  chapter_ref_id: "3" as EntityId,
  stack_ref_id: "s1" as EntityId,
  repeats_strategy: HabitRepeatsStrategy.ALL_SAME,
  repeats_in_period_count: 3,
});

describe("habitRowValues", () => {
  it("shows each row's part of the habit", () => {
    const values = habitRowValues({
      ...HABIT,
      gen_params: {
        ...HABIT.gen_params,
        actionable_from_day: 2,
        due_at_day: 5,
        skip_rule: "even" as RecurringTaskSkipRule,
      },
    });

    expect(values).toMatchObject({
      name: "Run",
      key: true,
      suspended: false,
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
      repeats: { strategy: HabitRepeatsStrategy.ALL_SAME, count: 3 },
      calendar: {
        schedulability: Schedulability.NOT_SCHEDULABLE,
        eventDurationMins: null,
        eventCount: null,
      },
    });
  });

  it("shows what is not set as empty", () => {
    const values = habitRowValues(
      aHabitOf("8", "Swim", RecurringTaskPeriod.DAILY),
    );

    expect(values.stack).toBeNull();
    expect(values.skipRule).toBe("");
    expect(values.repeats).toEqual({ strategy: null, count: null });
  });
});

describe("habitRowFields", () => {
  it("posts each row's values as the form has them", () => {
    expect(habitRowFields.key(false)).toEqual({ isKey: "false" });
    expect(habitRowFields.suspended(true)).toEqual({ suspended: "true" });
    expect(
      habitRowFields.lifePlan({ aspect: "1", chapter: null, goal: "4" }),
    ).toEqual({ aspect: "1", chapter: "", goal: "4" });
    expect(habitRowFields.stack(null)).toEqual({ stack: "" });
    expect(
      habitRowFields.window({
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
    expect(habitRowFields.repeats({ strategy: null, count: null })).toEqual({
      repeatsStrategy: "",
      repeatsInPeriodCount: "",
    });
    expect(
      habitRowFields.calendar({
        schedulability: Schedulability.SCHEDULABLE,
        eventDurationMins: 30,
        eventCount: null,
      }),
    ).toEqual({
      schedulability: Schedulability.SCHEDULABLE,
      schedulingEventDurationMins: "30",
      schedulingEventCount: "",
    });
  });
});

describe("the rows the tasks follow", () => {
  it("are those whose fields the inbox tasks copy", () => {
    expect(HABIT_ROWS.filter((row) => SYNCED_HABIT_ROWS.has(row))).toEqual([
      "name",
      "key",
      "eisen",
      "difficulty",
      "window",
      "skip-rule",
      "repeats",
    ]);
  });
});

describe("the problems held back before a save", () => {
  it("is an empty name", () => {
    expect(habitNameProblem("  ")).toBe("A habit needs a name");
    expect(habitNameProblem("Run")).toBeNull();
  });

  it.each([
    ["", null],
    ["even", null],
    ["every 3 1", null],
    ["every -1 -1", "Every needs a number of periods above 0"],
    ["every 3 3", "The offset must be from 0 to one less than the periods"],
  ])("for the skip rule %j is %j", (rule, problem) => {
    expect(habitSkipRuleProblem(rule)).toBe(problem);
  });

  it.each([
    [RecurringTaskPeriod.WEEKLY, null, null, null],
    [RecurringTaskPeriod.WEEKLY, HabitRepeatsStrategy.ALL_SAME, 2, null],
    [
      RecurringTaskPeriod.DAILY,
      HabitRepeatsStrategy.ALL_SAME,
      2,
      "A daily habit does not repeat in its day",
    ],
    [RecurringTaskPeriod.WEEKLY, null, 2, "Pick how the repeats are spread"],
    [
      RecurringTaskPeriod.WEEKLY,
      HabitRepeatsStrategy.ALL_SAME,
      1,
      "A habit that repeats does so 2 or more times",
    ],
    [
      RecurringTaskPeriod.WEEKLY,
      HabitRepeatsStrategy.ALL_SAME,
      null,
      "A habit that repeats does so 2 or more times",
    ],
  ])(
    "for a %s habit repeating %s %s times is %j",
    (period, strategy, count, problem) => {
      expect(habitRepeatsProblem(period)({ strategy, count })).toBe(problem);
    },
  );
});

describe("habitRowUpdateArgs", () => {
  const changed = (form: Record<string, string>) => {
    const args = habitRowUpdateArgs(
      "7",
      HabitRowFormSchema.parse(form) as HabitRowForm,
    );
    return Object.fromEntries(
      Object.entries(args).filter(
        ([field, action]) =>
          field !== "ref_id" &&
          (action as { should_change: boolean }).should_change,
      ),
    );
  };

  it("changes only the habit's ref and the row's fields", () => {
    const args = habitRowUpdateArgs("7", { row: "name", name: "Jog" });

    expect(args.ref_id).toBe("7");
    expect(changed({ row: "name", name: "Jog" })).toEqual({
      name: { should_change: true, value: "Jog" as HabitName },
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
      {
        row: "repeats",
        repeatsStrategy: HabitRepeatsStrategy.ALL_SAME,
        repeatsInPeriodCount: "3",
      },
      {
        repeats_strategy: {
          should_change: true,
          value: HabitRepeatsStrategy.ALL_SAME,
        },
        repeats_in_period_count: { should_change: true, value: 3 },
      },
    ],
    [
      { row: "repeats", repeatsStrategy: "", repeatsInPeriodCount: "" },
      {
        repeats_strategy: { should_change: true, value: null },
        repeats_in_period_count: { should_change: true, value: null },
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
