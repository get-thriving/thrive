import {
  Difficulty,
  Eisen,
  LifePlanEvalApproach,
  RecurringTaskPeriod,
  Schedulability,
} from "@jupiter/webapi-client";
import { describe, expect, it } from "vitest";

import {
  EvalSettingsRowFormSchema,
  evalDaysInAdvanceProblem,
  evalPeriodsProblem,
  evalSettingsNoUpdateArgs,
  evalSettingsRowFields,
  evalSettingsRowUpdateArgs,
  evalSettingsValues,
  isEvalPeriod,
} from "#/core/apps/life_plan/settings-rows";

const SETTINGS = {
  eval_periods: [RecurringTaskPeriod.YEARLY],
  eval_approach: LifePlanEvalApproach.TASK,
  eval_task_gen_params: null,
  eval_task_scheduling_params: null,
  eval_task_generation_in_advance_days: { [RecurringTaskPeriod.YEARLY]: 11 },
  eval_tasks: [],
} as never;

const NONE = {
  ...(SETTINGS as object),
  eval_approach: LifePlanEvalApproach.NONE,
  eval_periods: [],
  eval_task_generation_in_advance_days: {},
} as never;

const update = (form: Record<string, string>, current = SETTINGS) =>
  evalSettingsRowUpdateArgs(current, EvalSettingsRowFormSchema.parse(form));

describe("isEvalPeriod", () => {
  it("is a month, a quarter or a year", () => {
    expect(isEvalPeriod(RecurringTaskPeriod.QUARTERLY)).toBe(true);
    expect(isEvalPeriod(RecurringTaskPeriod.WEEKLY)).toBe(false);
  });
});

describe("evalSettingsValues", () => {
  it("shows the settings, with the task's defaults when there is none", () => {
    expect(
      evalSettingsValues({
        ...(SETTINGS as object),
        eval_periods: [RecurringTaskPeriod.WEEKLY, RecurringTaskPeriod.YEARLY],
      } as never),
    ).toEqual({
      periods: [RecurringTaskPeriod.YEARLY],
      approach: LifePlanEvalApproach.TASK,
      eisen: Eisen.IMPORTANT,
      difficulty: Difficulty.EASY,
      calendar: {
        schedulability: Schedulability.NOT_SCHEDULABLE,
        eventDurationMins: null,
        eventCount: null,
      },
      daysInAdvance: { yearly: 11 },
    });
  });

  it("shows the eval task as it is made", () => {
    expect(
      evalSettingsValues({
        ...(SETTINGS as object),
        eval_task_gen_params: {
          eisen: Eisen.URGENT,
          difficulty: Difficulty.HARD,
        },
        eval_task_scheduling_params: {
          schedulability: Schedulability.SCHEDULABLE,
          event_duration_mins: 45,
          event_count: 2,
        },
      } as never),
    ).toMatchObject({
      eisen: Eisen.URGENT,
      difficulty: Difficulty.HARD,
      calendar: {
        schedulability: Schedulability.SCHEDULABLE,
        eventDurationMins: 45,
        eventCount: 2,
      },
    });
  });
});

describe("evalSettingsRowFields", () => {
  it("posts each row as the form has it", () => {
    expect(
      evalSettingsRowFields.periods([RecurringTaskPeriod.MONTHLY]),
    ).toEqual({ periods: "monthly" });
    expect(evalSettingsRowFields.approach(LifePlanEvalApproach.NONE)).toEqual({
      evalApproach: LifePlanEvalApproach.NONE,
    });
    expect(evalSettingsRowFields.eisen(Eisen.URGENT)).toEqual({
      evalTaskEisen: Eisen.URGENT,
    });
    expect(evalSettingsRowFields.difficulty(Difficulty.HARD)).toEqual({
      evalTaskDifficulty: Difficulty.HARD,
    });
    expect(
      evalSettingsRowFields.calendar({
        schedulability: Schedulability.SCHEDULABLE,
        eventDurationMins: null,
        eventCount: 3,
      }),
    ).toEqual({
      schedulability: Schedulability.SCHEDULABLE,
      schedulingEventDurationMins: "",
      schedulingEventCount: "3",
    });
    expect(evalSettingsRowFields.daysInAdvance({ yearly: 4 })).toEqual({
      daysInAdvanceMonthly: "",
      daysInAdvanceQuarterly: "",
      daysInAdvanceYearly: "4",
    });
  });
});

describe("the row problems", () => {
  it("holds no period, and a cleared box of days", () => {
    expect(evalPeriodsProblem([])).toBe("Pick a period to evaluate");
    expect(evalPeriodsProblem([RecurringTaskPeriod.YEARLY])).toBeNull();
    expect(evalDaysInAdvanceProblem({ yearly: null })).toBe(
      "Each period needs its days in advance",
    );
    expect(evalDaysInAdvanceProblem({ yearly: 0 })).toBeNull();
  });
});

describe("evalSettingsRowUpdateArgs", () => {
  it("keeps the days of the periods kept, and starts a new one at one", () => {
    expect(update({ row: "eval-periods", periods: "yearly,monthly" })).toEqual({
      ...evalSettingsNoUpdateArgs(),
      eval_periods: { should_change: true, value: ["yearly", "monthly"] },
      eval_task_generation_in_advance_days: {
        should_change: true,
        value: { yearly: 11, monthly: 1 },
      },
    });
  });

  it("asks for no days when no task is made", () => {
    expect(
      update({ row: "eval-periods" }, NONE)
        .eval_task_generation_in_advance_days,
    ).toEqual({ should_change: true, value: {} });
  });

  it("drops the days and the task when none is made", () => {
    expect(
      update({ row: "eval-approach", evalApproach: LifePlanEvalApproach.NONE }),
    ).toEqual({
      ...evalSettingsNoUpdateArgs(),
      eval_approach: { should_change: true, value: LifePlanEvalApproach.NONE },
      eval_task_generation_in_advance_days: { should_change: true, value: {} },
      eval_task_eisen: { should_change: true, value: null },
      eval_task_difficulty: { should_change: true, value: null },
    });
  });

  it("starts a task with every period when none was picked", () => {
    expect(
      update(
        { row: "eval-approach", evalApproach: LifePlanEvalApproach.TASK },
        NONE,
      ),
    ).toMatchObject({
      eval_periods: {
        should_change: true,
        value: ["monthly", "quarterly", "yearly"],
      },
      eval_task_generation_in_advance_days: {
        should_change: true,
        value: { monthly: 1, quarterly: 1, yearly: 1 },
      },
      eval_task_eisen: { should_change: true, value: Eisen.IMPORTANT },
      eval_task_difficulty: { should_change: true, value: Difficulty.EASY },
    });
  });

  it("starts a task with the periods and params it had", () => {
    expect(
      update(
        { row: "eval-approach", evalApproach: LifePlanEvalApproach.TASK },
        {
          ...(SETTINGS as object),
          eval_task_gen_params: {
            eisen: Eisen.URGENT,
            difficulty: Difficulty.HARD,
          },
        } as never,
      ),
    ).toMatchObject({
      eval_periods: { should_change: true, value: ["yearly"] },
      eval_task_generation_in_advance_days: {
        should_change: true,
        value: { yearly: 11 },
      },
      eval_task_eisen: { should_change: true, value: Eisen.URGENT },
      eval_task_difficulty: { should_change: true, value: Difficulty.HARD },
    });
  });

  it("changes the task's params and calendar", () => {
    expect(
      update({ row: "eisen", evalTaskEisen: Eisen.URGENT }).eval_task_eisen,
    ).toEqual({ should_change: true, value: Eisen.URGENT });
    expect(
      update({ row: "difficulty", evalTaskDifficulty: Difficulty.HARD })
        .eval_task_difficulty,
    ).toEqual({ should_change: true, value: Difficulty.HARD });
    expect(
      update({ row: "calendar", schedulability: Schedulability.SCHEDULABLE })
        .schedulability,
    ).toEqual({ should_change: true, value: Schedulability.SCHEDULABLE });
  });

  it("changes the days of the periods evaluated, and only theirs", () => {
    expect(
      update({
        row: "days-in-advance",
        daysInAdvanceYearly: "5",
        daysInAdvanceMonthly: "2",
      }).eval_task_generation_in_advance_days,
    ).toEqual({ should_change: true, value: { yearly: 5 } });
    expect(
      update({ row: "days-in-advance" }, {
        ...(SETTINGS as object),
        eval_task_generation_in_advance_days: {},
      } as never).eval_task_generation_in_advance_days,
    ).toEqual({ should_change: true, value: { yearly: 1 } });
  });
});
