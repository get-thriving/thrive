// @vitest-environment node
import { describe, expect, it, vi } from "vitest";
import {
  Difficulty,
  Eisen,
  RecurringTaskPeriod,
  Schedulability,
  TimePlanGenerationApproach,
} from "@jupiter/webapi-client";

import { makeApiError, validationErrorBody } from "#/core/testing/api-error";
import { apiClient } from "#/core/testing/fake-api-client";
import { actionArgs, loaderArgs } from "#/core/testing/route-args";
import { expectPost } from "#/core/testing/route-cases";
import {
  action,
  loader,
} from "#/core/apps/time_plans/routes/time-plans/settings";

vi.mock(
  "#/core/infra/api-clients.server",
  () => import("#/core/testing/fake-api-clients-server"),
);

const PATH = "/app/workspace/apps/time-plans/settings";

describe("the time plan settings' loader", () => {
  it("loads how time plans are made", async () => {
    apiClient.timePlans.timePlanLoadSettings.mockResolvedValue({
      periods: [RecurringTaskPeriod.WEEKLY],
      generation_approach: TimePlanGenerationApproach.ONLY_PLAN,
      generation_in_advance_days: {},
      planning_task_gen_params: null,
      planning_task_scheduling_params: null,
      include_aspects_in_note: true,
      include_goals_in_note: false,
      planning_tasks: [],
    } as never);

    expect(await loader(loaderArgs(PATH))).toEqual({
      periods: [RecurringTaskPeriod.WEEKLY],
      generationApproach: TimePlanGenerationApproach.ONLY_PLAN,
      generationInAdvanceDays: {},
      planningTaskGenParams: null,
      planningTaskSchedulingParams: null,
      includeAspectsInNote: true,
      includeGoalsInNote: false,
      planningTasks: [],
    });
  });
});

describe("the time plan settings' action", () => {
  it("saves the settings, with only the days given", async () => {
    await expectPost(action, {
      path: PATH,
      form: {
        intent: "update",
        periods: `${RecurringTaskPeriod.DAILY},${RecurringTaskPeriod.WEEKLY}`,
        generationApproach: TimePlanGenerationApproach.BOTH_PLAN_AND_TASK,
        generationInAdvanceDaysForDaily: "1",
        generationInAdvanceDaysForWeekly: "2",
        planningTaskEisen: Eisen.IMPORTANT,
        planningTaskDifficulty: Difficulty.EASY,
        includeGoalsInNote: "on",
      },
      calls: "timePlans.timePlanUpdateSettings",
      with: {
        periods: {
          should_change: true,
          value: [RecurringTaskPeriod.DAILY, RecurringTaskPeriod.WEEKLY],
        },
        generation_approach: {
          should_change: true,
          value: TimePlanGenerationApproach.BOTH_PLAN_AND_TASK,
        },
        generation_in_advance_days: {
          should_change: true,
          value: {
            [RecurringTaskPeriod.DAILY]: 1,
            [RecurringTaskPeriod.WEEKLY]: 2,
          },
        },
        planning_task_eisen: { should_change: true, value: Eisen.IMPORTANT },
        planning_task_difficulty: {
          should_change: true,
          value: Difficulty.EASY,
        },
        include_aspects_in_note: { should_change: true, value: false },
        include_goals_in_note: { should_change: true, value: true },
        schedulability: { should_change: false },
        scheduling_event_duration_mins: { should_change: false },
        scheduling_event_count: { should_change: false },
      },
      to: PATH,
    });
  });

  it("saves how the planning tasks are scheduled", async () => {
    await expectPost(action, {
      path: PATH,
      form: {
        intent: "update",
        periods: RecurringTaskPeriod.WEEKLY,
        generationApproach: TimePlanGenerationApproach.NONE,
        schedulability: Schedulability.NOT_SCHEDULABLE,
      },
      calls: "timePlans.timePlanUpdateSettings",
      with: expect.objectContaining({
        generation_in_advance_days: { should_change: true, value: {} },
        schedulability: {
          should_change: true,
          value: Schedulability.NOT_SCHEDULABLE,
        },
      }),
      to: PATH,
    });
  });

  it("makes the planning tasks again", async () => {
    await expectPost(action, {
      path: PATH,
      form: { intent: "regen" },
      calls: "timePlans.timePlanRegen",
      with: {},
      to: PATH,
    });
  });

  it("shows what the WebAPI refused", async () => {
    apiClient.timePlans.timePlanRegen.mockRejectedValue(
      makeApiError(422, validationErrorBody("periods", "None")),
    );

    expect(await action(actionArgs(PATH, { intent: "regen" }))).toMatchObject({
      theType: "some-error-no-data",
    });
  });
});
