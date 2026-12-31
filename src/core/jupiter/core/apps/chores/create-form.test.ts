import {
  Difficulty,
  Eisen,
  RecurringTaskPeriod,
  Schedulability,
  TimePlanActivityFeasability,
  TimePlanActivityKind,
} from "@jupiter/webapi-client";
import { describe, expect, it } from "vitest";

import {
  choreCreateArgs,
  ChoreCreateFormSchema,
} from "#/core/apps/chores/create-form";

const BARE = {
  name: "Water the plants",
  period: "weekly",
  eisen: "regular",
  difficulty: "easy",
};

describe("the chore creation form", () => {
  it("creates a chore with what the form leaves blank left out", () => {
    const form = ChoreCreateFormSchema.parse({
      ...BARE,
      aspect: "",
      dueAtDay: "",
      schedulability: Schedulability.NOT_SCHEDULABLE,
    });

    expect(choreCreateArgs(form)).toEqual({
      name: "Water the plants",
      time_plan_ref_id: undefined,
      time_plan_activity_kind: undefined,
      time_plan_activity_feasability: undefined,
      aspect_ref_id: undefined,
      chapter_ref_id: undefined,
      goal_ref_id: undefined,
      period: RecurringTaskPeriod.WEEKLY,
      is_key: false,
      eisen: Eisen.REGULAR,
      difficulty: Difficulty.EASY,
      actionable_from_day: undefined,
      actionable_from_month: undefined,
      due_at_day: undefined,
      due_at_month: undefined,
      skip_rule: undefined,
      stack_ref_id: undefined,
      must_do: false,
      start_at_date: undefined,
      end_at_date: undefined,
      schedulability: Schedulability.NOT_SCHEDULABLE,
    });
  });

  it("creates a chore with all the form says, and its activity in a time plan", () => {
    const form = ChoreCreateFormSchema.parse({
      ...BARE,
      aspect: "1",
      chapter: "2",
      goal: "3",
      stack: "4",
      isKey: "on",
      mustDo: "on",
      actionableFromDay: "2",
      actionableFromMonth: "1",
      dueAtDay: "5",
      dueAtMonth: "3",
      skipRule: "even",
      startAtDate: "2026-06-01",
      endAtDate: "2026-12-31",
      timePlanActivityKind: "finish",
      timePlanActivityFeasability: "must-do",
      schedulability: "schedulable",
      schedulingEventDurationMins: "20",
      schedulingEventCount: "2",
    });

    expect(choreCreateArgs(form, "9")).toMatchObject({
      time_plan_ref_id: "9",
      time_plan_activity_kind: TimePlanActivityKind.FINISH,
      time_plan_activity_feasability: TimePlanActivityFeasability.MUST_DO,
      aspect_ref_id: "1",
      chapter_ref_id: "2",
      goal_ref_id: "3",
      stack_ref_id: "4",
      is_key: true,
      must_do: true,
      actionable_from_day: 2,
      actionable_from_month: 1,
      due_at_day: 5,
      due_at_month: 3,
      skip_rule: "even",
      start_at_date: "2026-06-01",
      end_at_date: "2026-12-31",
      schedulability: Schedulability.SCHEDULABLE,
      scheduling_event_duration_mins: 20,
      scheduling_event_count: 2,
    });
  });

  it("refuses a form with no period, or one it does not know", () => {
    expect(() =>
      ChoreCreateFormSchema.parse({ ...BARE, period: undefined }),
    ).toThrow();
    expect(() =>
      ChoreCreateFormSchema.parse({ ...BARE, period: "hourly" }),
    ).toThrow();
  });
});
