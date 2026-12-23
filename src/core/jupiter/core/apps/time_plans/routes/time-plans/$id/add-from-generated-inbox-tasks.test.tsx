// @vitest-environment node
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
import {
  action,
  loader,
} from "#/core/apps/time_plans/routes/time-plans/$id/add-from-generated-inbox-tasks";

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
  "/app/workspace/apps/time-plans/tp/add-from-generated-inbox-tasks?showFromPeriod=weekly&time-plan%5Bview%5D=calendar";

describe("adding generated tasks to a time plan", () => {
  it("loads the plan and the generated tasks", async () => {
    withTimePlan();
    apiClient.inboxTasks.inboxTaskFind.mockResolvedValue({
      entries: [{ inbox_task: { ref_id: "i" } }],
    } as never);

    expect(await loader(loaderArgs(PATH, PARAMS))).toEqual({
      timePlan: { ref_id: "tp", period: RecurringTaskPeriod.WEEKLY },
      activities: [{ ref_id: "a" }],
      inboxTasks: [{ inbox_task: { ref_id: "i" } }],
    });
    expect(apiClient.inboxTasks.inboxTaskFind).toHaveBeenCalledWith(
      expect.objectContaining({ filter_just_generated: true }),
    );
  });

  it("makes the tasks for the period and comes back to the same list", async () => {
    await expectPost(action, {
      path: PATH,
      params: PARAMS,
      form: {
        intent: "gen",
        rightNow: "2026-06-15",
        period: RecurringTaskPeriod.WEEKLY,
      },
      calls: "timePlans.timePlanGenForTimePlan",
      with: { right_now: "2026-06-15", period: [RecurringTaskPeriod.WEEKLY] },
      to: "/app/workspace/apps/time-plans/tp/add-from-generated-inbox-tasks?showFromPeriod=weekly&time-plan%5Bview%5D=calendar",
    });
  });

  it("comes back to the whole list when it showed it", async () => {
    await expectPost(action, {
      path: "/app/workspace/apps/time-plans/tp/add-from-generated-inbox-tasks",
      params: PARAMS,
      form: {
        intent: "gen",
        rightNow: "2026-06-15",
        period: RecurringTaskPeriod.WEEKLY,
      },
      calls: "timePlans.timePlanGenForTimePlan",
      with: expect.anything(),
      to: "/app/workspace/apps/time-plans/tp/add-from-generated-inbox-tasks?",
    });
  });

  it("adds the tasks, with their dates, and goes back to the plan", async () => {
    await expectPost(action, {
      path: PATH,
      params: PARAMS,
      form: { intent: "add", targetInboxTaskRefIds: "x", ...PICK },
      calls: "timePlans.timePlanAssociateWithInboxTasks",
      with: {
        ref_id: "tp",
        inbox_task_ref_ids: ["x"],
        override_existing_dates: true,
        ...PICK,
      },
      to: "/app/workspace/apps/time-plans/tp?time-plan%5Bview%5D=calendar",
    });
  });

  it("shows what the WebAPI refused", async () => {
    apiClient.timePlans.timePlanAssociateWithInboxTasks.mockRejectedValue(
      makeApiError(422, validationErrorBody("ref_id", "Not allowed")),
    );

    expect(
      await action(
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
