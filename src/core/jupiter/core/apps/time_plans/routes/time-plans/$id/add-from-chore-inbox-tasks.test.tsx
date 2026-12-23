// @vitest-environment node
import { describe, expect, it, vi } from "vitest";
import {
  RecurringTaskPeriod,
  SyncTarget,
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
} from "#/core/apps/time_plans/routes/time-plans/$id/add-from-chore-inbox-tasks";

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
  "/app/workspace/apps/time-plans/tp/add-from-chore-inbox-tasks?choreRefId=e&timePlanActivityRefId=a&time-plan%5Bview%5D=calendar";

describe("adding the tasks of a chore to a time plan", () => {
  it("loads the plan, the chore and its tasks", async () => {
    withTimePlan();
    apiClient.chores.choreLoad.mockResolvedValue({
      chore: { ref_id: "e" },
    } as never);
    apiClient.inboxTasks.inboxTaskFind.mockResolvedValue({
      entries: [{ inbox_task: { ref_id: "i" } }],
    } as never);

    expect(await loader(loaderArgs(PATH, PARAMS))).toEqual({
      timePlan: { ref_id: "tp", period: RecurringTaskPeriod.WEEKLY },
      activities: [{ ref_id: "a" }],
      chore: { ref_id: "e" },
      inboxTasks: [{ inbox_task: { ref_id: "i" } }],
      choreRefId: "e",
      timePlanActivityRefId: "a",
    });
    expect(apiClient.inboxTasks.inboxTaskFind).toHaveBeenCalledWith(
      expect.objectContaining({
        filter_namespace: ["Chore:std"],
        filter_source_entity_ref_ids: ["e"],
      }),
    );
  });

  it("is not found for a chore that is not there", async () => {
    withTimePlan();
    apiClient.chores.choreLoad.mockRejectedValue(makeApiError(404));
    apiClient.inboxTasks.inboxTaskFind.mockResolvedValue({
      entries: [],
    } as never);

    await expect(loader(loaderArgs(PATH, PARAMS))).rejects.toMatchObject({
      status: 404,
    });
  });

  it("makes the chore's tasks for the period and comes back", async () => {
    await expectPost(action, {
      path: PATH,
      params: PARAMS,
      form: {
        intent: "gen",
        rightNow: "2026-06-15",
        period: RecurringTaskPeriod.WEEKLY,
      },
      calls: "gen.genDo",
      with: {
        gen_even_if_not_modified: false,
        today: "2026-06-15",
        gen_targets: [SyncTarget.CHORES],
        period: [RecurringTaskPeriod.WEEKLY],
        filter_chore_ref_ids: ["e"],
      },
      to: "/app/workspace/apps/time-plans/tp/add-from-chore-inbox-tasks?choreRefId=e&timePlanActivityRefId=a&time-plan%5Bview%5D=calendar",
    });
  });

  it("adds the tasks, with their dates, and goes back to the activity", async () => {
    await expectPost(action, {
      path: PATH,
      params: PARAMS,
      form: { intent: "add", targetInboxTaskRefIds: "x,y", ...PICK },
      calls: "timePlans.timePlanAssociateWithInboxTasks",
      with: {
        ref_id: "tp",
        inbox_task_ref_ids: ["x", "y"],
        override_existing_dates: true,
        ...PICK,
      },
      to: "/app/workspace/apps/time-plans/tp/a?time-plan%5Bview%5D=calendar",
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
          { intent: "add", targetInboxTaskRefIds: "", ...PICK },
          PARAMS,
        ),
      ),
    ).toMatchObject({
      theType: "some-error-no-data",
    });
  });
});
