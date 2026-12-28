import {
  Difficulty,
  Eisen,
  TimePlanGenerationApproach,
  RecurringTaskPeriod,
  Schedulability,
} from "@jupiter/webapi-client";
import { describe, expect, it } from "vitest";

import {
  TimePlanSettingsRowFormSchema,
  daysInAdvanceProblem,
  timePlanSettingsNoUpdateArgs,
  timePlanSettingsRowFields,
  timePlanSettingsRowUpdateArgs,
  timePlanSettingsValues,
} from "#/core/apps/time_plans/settings-rows";

const SETTINGS = {
  periods: [RecurringTaskPeriod.WEEKLY, RecurringTaskPeriod.MONTHLY],
  generation_approach: TimePlanGenerationApproach.ONLY_PLAN,
  generation_in_advance_days: {
    [RecurringTaskPeriod.WEEKLY]: 3,
    [RecurringTaskPeriod.MONTHLY]: 5,
  },
  planning_task_gen_params: null,
  planning_task_scheduling_params: null,
  include_aspects_in_note: true,
  include_goals_in_note: false,
  planning_tasks: [],
} as never;

const update = (form: Record<string, string>, current = SETTINGS) =>
  timePlanSettingsRowUpdateArgs(
    current,
    TimePlanSettingsRowFormSchema.parse(form),
  );

describe("timePlanSettingsValues", () => {
  it("shows the settings, with the planning task's defaults when there is none", () => {
    expect(timePlanSettingsValues(SETTINGS)).toEqual({
      periods: [RecurringTaskPeriod.WEEKLY, RecurringTaskPeriod.MONTHLY],
      approach: TimePlanGenerationApproach.ONLY_PLAN,
      aspects: true,
      goals: false,
      eisen: Eisen.IMPORTANT,
      difficulty: Difficulty.EASY,
      calendar: {
        schedulability: Schedulability.NOT_SCHEDULABLE,
        eventDurationMins: null,
        eventCount: null,
      },
      daysInAdvance: { weekly: 3, monthly: 5 },
    });
  });

  it("shows the planning task as it is made", () => {
    expect(
      timePlanSettingsValues({
        ...(SETTINGS as object),
        planning_task_gen_params: {
          eisen: Eisen.URGENT,
          difficulty: Difficulty.HARD,
        },
        planning_task_scheduling_params: {
          schedulability: Schedulability.SCHEDULABLE,
          event_duration_mins: 20,
          event_count: 1,
        },
      } as never),
    ).toMatchObject({
      eisen: Eisen.URGENT,
      difficulty: Difficulty.HARD,
      calendar: {
        schedulability: Schedulability.SCHEDULABLE,
        eventDurationMins: 20,
        eventCount: 1,
      },
    });
  });
});

describe("timePlanSettingsRowFields", () => {
  it("posts each row as the form has it", () => {
    expect(
      timePlanSettingsRowFields.periods([
        RecurringTaskPeriod.DAILY,
        RecurringTaskPeriod.YEARLY,
      ]),
    ).toEqual({ periods: "daily,yearly" });
    expect(
      timePlanSettingsRowFields.approach(TimePlanGenerationApproach.NONE),
    ).toEqual({ generationApproach: TimePlanGenerationApproach.NONE });
    expect(timePlanSettingsRowFields.aspects(false)).toEqual({
      include: "false",
    });
    expect(timePlanSettingsRowFields.goals(true)).toEqual({ include: "true" });
    expect(timePlanSettingsRowFields.eisen(Eisen.URGENT)).toEqual({
      planningTaskEisen: Eisen.URGENT,
    });
    expect(timePlanSettingsRowFields.difficulty(Difficulty.HARD)).toEqual({
      planningTaskDifficulty: Difficulty.HARD,
    });
    expect(
      timePlanSettingsRowFields.calendar({
        schedulability: Schedulability.SCHEDULABLE,
        eventDurationMins: 30,
        eventCount: null,
      }),
    ).toEqual({
      schedulability: Schedulability.SCHEDULABLE,
      schedulingEventDurationMins: "30",
      schedulingEventCount: "",
    });
    expect(timePlanSettingsRowFields.daysInAdvance({ weekly: 2 })).toEqual({
      daysInAdvanceDaily: "",
      daysInAdvanceWeekly: "2",
      daysInAdvanceMonthly: "",
      daysInAdvanceQuarterly: "",
      daysInAdvanceYearly: "",
    });
  });
});

describe("timePlanSettingsRowUpdateArgs", () => {
  it("keeps the days of the periods kept, and starts a new one at one", () => {
    expect(update({ row: "periods", periods: "weekly,daily" })).toEqual({
      ...timePlanSettingsNoUpdateArgs(),
      periods: { should_change: true, value: ["weekly", "daily"] },
      generation_in_advance_days: {
        should_change: true,
        value: { weekly: 3, daily: 1 },
      },
    });
  });

  it("plans no period when none is posted", () => {
    expect(update({ row: "periods" }).periods).toEqual({
      should_change: true,
      value: [],
    });
  });

  it("asks for no days when nothing is made", () => {
    expect(
      update({ row: "periods", periods: "daily" }, {
        ...(SETTINGS as object),
        generation_approach: TimePlanGenerationApproach.NONE,
      } as never).generation_in_advance_days,
    ).toEqual({ should_change: true, value: {} });
  });

  it("drops the days and the planning task when nothing is made", () => {
    const args = update({
      row: "approach",
      generationApproach: TimePlanGenerationApproach.NONE,
    });

    expect(args.generation_in_advance_days).toEqual({
      should_change: true,
      value: {},
    });
    expect(args.planning_task_eisen).toEqual({
      should_change: true,
      value: null,
    });
    expect(args.planning_task_difficulty).toEqual({
      should_change: true,
      value: null,
    });
  });

  it("starts the planning task with the defaults, or as it was", () => {
    const both = {
      row: "approach",
      generationApproach: TimePlanGenerationApproach.BOTH_PLAN_AND_TASK,
    };
    expect(update(both)).toMatchObject({
      generation_approach: {
        should_change: true,
        value: TimePlanGenerationApproach.BOTH_PLAN_AND_TASK,
      },
      generation_in_advance_days: {
        should_change: true,
        value: { weekly: 3, monthly: 5 },
      },
      planning_task_eisen: { should_change: true, value: Eisen.IMPORTANT },
      planning_task_difficulty: { should_change: true, value: Difficulty.EASY },
    });
    expect(
      update(both, {
        ...(SETTINGS as object),
        planning_task_gen_params: {
          eisen: Eisen.URGENT,
          difficulty: Difficulty.HARD,
        },
      } as never),
    ).toMatchObject({
      planning_task_eisen: { should_change: true, value: Eisen.URGENT },
      planning_task_difficulty: { should_change: true, value: Difficulty.HARD },
    });
  });

  it("changes the note's switches, the planning task and its calendar", () => {
    expect(
      update({ row: "aspects", include: "false" }).include_aspects_in_note,
    ).toEqual({ should_change: true, value: false });
    expect(
      update({ row: "goals", include: "true" }).include_goals_in_note,
    ).toEqual({ should_change: true, value: true });
    expect(
      update({ row: "eisen", planningTaskEisen: Eisen.URGENT })
        .planning_task_eisen,
    ).toEqual({ should_change: true, value: Eisen.URGENT });
    expect(
      update({ row: "difficulty", planningTaskDifficulty: Difficulty.HARD })
        .planning_task_difficulty,
    ).toEqual({ should_change: true, value: Difficulty.HARD });
    expect(
      update({
        row: "calendar",
        schedulability: Schedulability.NOT_SCHEDULABLE,
      }).schedulability,
    ).toEqual({ should_change: true, value: Schedulability.NOT_SCHEDULABLE });
  });

  it("changes the days of the periods planned, and only theirs", () => {
    expect(
      update({
        row: "days-in-advance",
        daysInAdvanceWeekly: "4",
        daysInAdvanceDaily: "9",
      }).generation_in_advance_days,
    ).toEqual({ should_change: true, value: { weekly: 4, monthly: 5 } });
    expect(
      update({ row: "days-in-advance" }, {
        ...(SETTINGS as object),
        generation_in_advance_days: {},
      } as never).generation_in_advance_days,
    ).toEqual({ should_change: true, value: { weekly: 1, monthly: 1 } });
  });
});

describe("daysInAdvanceProblem", () => {
  it("holds a cleared box", () => {
    expect(daysInAdvanceProblem({ weekly: null })).toBe(
      "Each period needs its days in advance",
    );
    expect(daysInAdvanceProblem({ weekly: 0 })).toBeNull();
  });
});
