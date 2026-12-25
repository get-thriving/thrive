import { describe, expect, it, vi } from "vitest";
import {
  RecurringTaskPeriod,
  TimePlanActivityFeasability,
  TimePlanActivityKind,
} from "@jupiter/webapi-client";

import { makeApiError, validationErrorBody } from "#/core/testing/api-error";
import { apiClient } from "#/core/testing/fake-api-client";
import { actionArgs, loaderArgs } from "#/core/testing/route-args";
import { expectPost } from "#/core/testing/route-cases";
import { aBigPlan } from "#/core/apps/big_plans/testing/big-plan";
import {
  type TaskPickerPage,
  describeTaskPickerPage,
} from "#/core/apps/time_plans/testing/task-picker-page";
import * as page from "#/core/apps/time_plans/routes/time-plans/$id/add-from-big-plan-inbox-tasks";

vi.mock(
  "#/core/infra/api-clients.server",
  () => import("#/core/testing/fake-api-clients-server"),
);

const PARAMS = { id: "tp" };
const PICK = {
  kind: TimePlanActivityKind.FINISH,
  feasability: TimePlanActivityFeasability.MUST_DO,
};

function withTimePlan(period = RecurringTaskPeriod.WEEKLY, extra = {}) {
  apiClient.timePlans.timePlanLoad.mockResolvedValue({
    time_plan: { ref_id: "tp", period },
    activities: [{ ref_id: "a" }],
    ...extra,
  } as never);
}

const PATH =
  "/app/workspace/apps/time-plans/tp/add-from-big-plan-inbox-tasks?bigPlanRefId=e&timePlanActivityRefId=a&time-plan%5Bview%5D=calendar";

describe("adding the tasks of a big plan to a time plan", () => {
  it("loads the plan, the big plan and its tasks", async () => {
    withTimePlan();
    apiClient.bigPlans.bigPlanLoad.mockResolvedValue({
      big_plan: { ref_id: "e" },
    } as never);
    apiClient.inboxTasks.inboxTaskFind.mockResolvedValue({
      entries: [{ inbox_task: { ref_id: "i" } }],
    } as never);

    expect(await page.loader(loaderArgs(PATH, PARAMS))).toEqual({
      timePlan: { ref_id: "tp", period: RecurringTaskPeriod.WEEKLY },
      activities: [{ ref_id: "a" }],
      bigPlan: { ref_id: "e" },
      inboxTasks: [{ inbox_task: { ref_id: "i" } }],
      bigPlanRefId: "e",
      timePlanActivityRefId: "a",
    });
    expect(apiClient.inboxTasks.inboxTaskFind).toHaveBeenCalledWith(
      expect.objectContaining({
        filter_namespace: ["BigPlan:std"],
        filter_source_entity_ref_ids: ["e"],
      }),
    );
  });

  it("is not found for a big plan that is not there", async () => {
    withTimePlan();
    apiClient.bigPlans.bigPlanLoad.mockRejectedValue(makeApiError(404));
    apiClient.inboxTasks.inboxTaskFind.mockResolvedValue({
      entries: [],
    } as never);

    await expect(page.loader(loaderArgs(PATH, PARAMS))).rejects.toMatchObject({
      status: 404,
    });
  });

  it.each([
    ["add", false],
    ["add-and-override", true],
  ])("does %s, overriding the dates: %s", async (intent, override) => {
    await expectPost(page.action, {
      path: PATH,
      params: PARAMS,
      form: { intent, targetInboxTaskRefIds: "x,y", ...PICK },
      calls: "timePlans.timePlanAssociateWithInboxTasks",
      with: {
        ref_id: "tp",
        inbox_task_ref_ids: ["x", "y"],
        override_existing_dates: override,
        ...PICK,
      },
      to: "/app/workspace/apps/time-plans/tp/a?time-plan%5Bview%5D=calendar",
    });
  });

  it("adds none when none are picked", async () => {
    await expectPost(page.action, {
      path: PATH,
      params: PARAMS,
      form: { intent: "add", targetInboxTaskRefIds: "", ...PICK },
      calls: "timePlans.timePlanAssociateWithInboxTasks",
      with: expect.objectContaining({ inbox_task_ref_ids: [] }),
      to: "/app/workspace/apps/time-plans/tp/a?time-plan%5Bview%5D=calendar",
    });
  });

  it("shows what the WebAPI refused", async () => {
    apiClient.timePlans.timePlanAssociateWithInboxTasks.mockRejectedValue(
      makeApiError(422, validationErrorBody("ref_id", "Not allowed")),
    );

    expect(
      await page.action(
        actionArgs(
          PATH,
          { intent: "add", targetInboxTaskRefIds: "x", ...PICK },
          PARAMS,
        ),
      ),
    ).toMatchObject({
      theType: "some-error-no-data",
    });
  });
});

const MOVE = aBigPlan("e", "Move house");

const ABOUT: TaskPickerPage = {
  page,
  path: PATH,
  pattern: "/app/workspace/apps/time-plans/:id/add-from-big-plan-inbox-tasks",
  panelId: "time-plan-add-from-big-plan-inbox-tasks",
  target: "BigPlan:std:e",
  loaderData: ({ timePlan, activities, tasks, activityRefId }) => ({
    timePlan,
    activities,
    bigPlan: MOVE,
    inboxTasks: tasks.map((inbox_task) => ({ inbox_task, big_plan: MOVE })),
    bigPlanRefId: "e",
    timePlanActivityRefId: activityRefId,
  }),
  defaultFeasability: TimePlanActivityFeasability.NICE_TO_HAVE,
  buttons: ["Add", "Add And Override Dates"],
  closeTo: "/app/workspace/apps/time-plans/tp/a?time-plan%5Bview%5D=calendar",
  errorCloseTo:
    "/app/workspace/apps/time-plans/tp?time-plan%5Bview%5D=calendar",
};

describeTaskPickerPage(ABOUT);
