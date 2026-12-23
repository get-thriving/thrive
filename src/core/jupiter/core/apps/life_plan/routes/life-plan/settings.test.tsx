// @vitest-environment node
import { describe, expect, it, vi } from "vitest";
import {
  Difficulty,
  Eisen,
  LifePlanEvalApproach,
  RecurringTaskPeriod,
  Schedulability,
} from "@jupiter/webapi-client";

import { makeApiError, validationErrorBody } from "#/core/testing/api-error";
import { apiClient } from "#/core/testing/fake-api-client";
import { actionArgs, loaderArgs } from "#/core/testing/route-args";
import { expectPost, withSummaries } from "#/core/testing/route-cases";
import {
  action,
  loader,
} from "#/core/apps/life_plan/routes/life-plan/settings";

vi.mock(
  "#/core/infra/api-clients.server",
  () => import("#/core/testing/fake-api-clients-server"),
);

const PATH = "/app/workspace/apps/life-plan/settings";

describe("the life plan settings' loader", () => {
  it("loads the life plan and how it is evaluated", async () => {
    withSummaries([], { life_plan: { ref_id: "lp" } });
    apiClient.lifePlan.lifePlanLoadEvalSettings.mockResolvedValue({
      eval_periods: [RecurringTaskPeriod.YEARLY],
      eval_approach: LifePlanEvalApproach.NONE,
      eval_task_gen_params: null,
      eval_task_scheduling_params: null,
      eval_task_generation_in_advance_days: {},
      eval_tasks: [],
    } as never);

    expect(await loader(loaderArgs(PATH))).toEqual({
      lifePlan: { ref_id: "lp" },
      evalPeriods: [RecurringTaskPeriod.YEARLY],
      evalApproach: LifePlanEvalApproach.NONE,
      evalTaskGenParams: null,
      evalTaskSchedulingParams: null,
      evalTaskGenerationInAdvanceDays: {},
      evalTasks: [],
    });
  });
});

describe("the life plan settings' action", () => {
  it("saves the birthday and the year of birth", async () => {
    await expectPost(action, {
      path: PATH,
      form: { intent: "update", birthday: "12 Mar", birthYear: "1990" },
      calls: "lifePlan.lifePlanUpdate",
      with: {
        birthday: { should_change: true, value: "12 Mar" },
        birth_year: { should_change: true, value: 1990 },
      },
      to: PATH,
    });
  });

  it("saves how the life plan is evaluated, with only the days given", async () => {
    await expectPost(action, {
      path: PATH,
      form: {
        intent: "update-eval-settings",
        evalPeriods: `${RecurringTaskPeriod.MONTHLY},${RecurringTaskPeriod.YEARLY}`,
        evalApproach: LifePlanEvalApproach.TASK,
        evalTaskGenerationInAdvanceDaysForMonthly: "3",
        evalTaskGenerationInAdvanceDaysForYearly: "14",
        evalTaskEisen: Eisen.IMPORTANT,
        evalTaskDifficulty: Difficulty.HARD,
        schedulability: Schedulability.NOT_SCHEDULABLE,
      },
      calls: "lifePlan.lifePlanUpdateEvalSettings",
      with: {
        eval_periods: {
          should_change: true,
          value: [RecurringTaskPeriod.MONTHLY, RecurringTaskPeriod.YEARLY],
        },
        eval_approach: {
          should_change: true,
          value: LifePlanEvalApproach.TASK,
        },
        eval_task_eisen: { should_change: true, value: Eisen.IMPORTANT },
        eval_task_difficulty: { should_change: true, value: Difficulty.HARD },
        eval_task_generation_in_advance_days: {
          should_change: true,
          value: {
            [RecurringTaskPeriod.MONTHLY]: 3,
            [RecurringTaskPeriod.YEARLY]: 14,
          },
        },
        schedulability: {
          should_change: true,
          value: Schedulability.NOT_SCHEDULABLE,
        },
        scheduling_event_duration_mins: { should_change: true, value: null },
        scheduling_event_count: { should_change: true, value: null },
      },
      to: PATH,
    });
  });

  it("makes the evaluation tasks again", async () => {
    await expectPost(action, {
      path: PATH,
      form: { intent: "regen" },
      calls: "lifePlan.lifePlanRegen",
      with: {},
      to: PATH,
    });
  });

  it("shows what the WebAPI refused", async () => {
    apiClient.lifePlan.lifePlanUpdate.mockRejectedValue(
      makeApiError(422, validationErrorBody("birthday", "Not a day")),
    );

    expect(
      await action(
        actionArgs(PATH, {
          intent: "update",
          birthday: "x",
          birthYear: "1990",
        }),
      ),
    ).toMatchObject({ theType: "some-error-no-data" });
  });
});
