// @vitest-environment node
import { describe, expect, it, vi } from "vitest";
import {
  RecurringTaskPeriod,
  TimePlanActivityFeasability,
  TimePlanActivityKind,
  WorkspaceFeature,
} from "@jupiter/webapi-client";

import { makeApiError, validationErrorBody } from "#/core/testing/api-error";
import { apiClient } from "#/core/testing/fake-api-client";
import { actionArgs, loaderArgs } from "#/core/testing/route-args";
import { expectPost, withSummaries } from "#/core/testing/route-cases";
import {
  action,
  loader,
} from "#/core/apps/time_plans/routes/time-plans/$id/add-from-current-time-plans/$otherTimePlanId";

vi.mock(
  "#/core/infra/api-clients.server",
  () => import("#/core/testing/fake-api-clients-server"),
);

const PATH =
  "/app/workspace/apps/time-plans/tp/add-from-current-time-plans/other";
const PARAMS = { id: "tp", otherTimePlanId: "other" };
const PICK = {
  kind: TimePlanActivityKind.MAKE_PROGRESS,
  feasability: TimePlanActivityFeasability.STRETCH,
};

function withPlans(higher: boolean) {
  apiClient.timePlans.timePlanLoad.mockImplementation((async (args: {
    ref_id: string;
  }) => {
    switch (args.ref_id) {
      case "tp":
        return { time_plan: { ref_id: "tp" }, activities: [{ ref_id: "a" }] };
      case "other":
        return {
          time_plan: {
            ref_id: "other",
            right_now: "2026-06-08",
            period: RecurringTaskPeriod.WEEKLY,
          },
          activities: [{ ref_id: "oa" }],
          target_inbox_tasks: [{ ref_id: "i" }],
          target_big_plans: [],
          target_todo_tasks: [],
          target_habits: [],
          target_habit_stacks: [],
          target_chore_stacks: [],
          target_chores: [],
          activity_doneness: { oa: {} },
          higher_time_plan: higher ? { ref_id: "month" } : null,
          previous_time_plan: null,
        };
      case "month":
        return { sub_period_time_plans: [{ ref_id: "other" }] };
    }
    throw new Error(`No time plan ${args.ref_id}`);
  }) as never);
}

describe("the page that adds activities from another time plan", () => {
  it("loads both plans, the other's higher plan and its calendar", async () => {
    withSummaries();
    withPlans(true);
    apiClient.calendar.calendarLoadForDateAndPeriod.mockResolvedValue({
      entries: {
        todo_task_entries: [{ ref_id: "te" }],
        big_plan_entries: [{ ref_id: "be" }],
      },
    } as never);

    expect(await loader(loaderArgs(PATH, PARAMS))).toMatchObject({
      mainTimePlan: { ref_id: "tp" },
      mainActivities: [{ ref_id: "a" }],
      otherTimePlan: { ref_id: "other" },
      otherActivities: [{ ref_id: "oa" }],
      otherTargetInboxTasks: [{ ref_id: "i" }],
      otherTimeEventForInboxTasks: [{ ref_id: "te" }],
      otherTimeEventForBigPlans: [{ ref_id: "be" }],
      otherActivityTimeEventBlocks: [],
      otherHigherTimePlan: { ref_id: "month" },
      otherHigherTimePlanSubTimePlans: [{ ref_id: "other" }],
    });
    expect(
      apiClient.calendar.calendarLoadForDateAndPeriod,
    ).toHaveBeenCalledWith({
      right_now: "2026-06-08",
      period: RecurringTaskPeriod.WEEKLY,
    });
  });

  it("loads no calendar without the schedule, nor a higher plan when there is none", async () => {
    withSummaries([WorkspaceFeature.SCHEDULE]);
    withPlans(false);

    expect(await loader(loaderArgs(PATH, PARAMS))).toMatchObject({
      otherTimeEventForInboxTasks: [],
      otherTimeEventForBigPlans: [],
      otherHigherTimePlanSubTimePlans: undefined,
    });
    expect(
      apiClient.calendar.calendarLoadForDateAndPeriod,
    ).not.toHaveBeenCalled();
    expect(apiClient.timePlans.timePlanLoad).toHaveBeenCalledTimes(2);
  });

  it("is not found for a plan that is not there", async () => {
    withSummaries();
    apiClient.timePlans.timePlanLoad.mockRejectedValue(makeApiError(404));

    await expect(loader(loaderArgs(PATH, PARAMS))).rejects.toMatchObject({
      status: 404,
    });
  });

  it.each([
    ["add", false],
    ["add-and-override", true],
  ])("does %s, overriding the dates: %s", async (intent, override) => {
    await expectPost(action, {
      path: `${PATH}?time-plan%5Bview%5D=calendar`,
      params: PARAMS,
      form: { intent, targetActivitiesRefIds: "oa,ob", ...PICK },
      calls: "timePlans.timePlanAssociateWithActivities",
      with: {
        ref_id: "tp",
        other_time_plan_ref_id: "other",
        activity_ref_ids: ["oa", "ob"],
        ...PICK,
        override_existing_dates: override,
      },
      to: "/app/workspace/apps/time-plans/tp?time-plan%5Bview%5D=calendar",
    });
  });

  it("shows what the WebAPI refused", async () => {
    apiClient.timePlans.timePlanAssociateWithActivities.mockRejectedValue(
      makeApiError(422, validationErrorBody("activity_ref_ids", "Not there")),
    );

    expect(
      await action(
        actionArgs(
          PATH,
          { intent: "add", targetActivitiesRefIds: "", ...PICK },
          PARAMS,
        ),
      ),
    ).toMatchObject({ theType: "some-error-no-data" });
  });
});
