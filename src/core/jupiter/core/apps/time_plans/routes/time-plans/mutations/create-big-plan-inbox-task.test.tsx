// @vitest-environment node
import { describe, expect, it, vi } from "vitest";
import {
  Difficulty,
  Eisen,
  TimePlanActivityFeasability,
  TimePlanActivityKind,
} from "@jupiter/webapi-client";

import { makeApiError, validationErrorBody } from "#/core/testing/api-error";
import { apiClient } from "#/core/testing/fake-api-client";
import { actionArgs } from "#/core/testing/route-args";
import { expectPost } from "#/core/testing/route-cases";
import { action } from "#/core/apps/time_plans/routes/time-plans/mutations/create-big-plan-inbox-task";

vi.mock(
  "#/core/infra/api-clients.server",
  () => import("#/core/testing/fake-api-clients-server"),
);

const PATH =
  "/app/workspace/apps/time-plans/mutations/create-big-plan-inbox-task";

describe("making a task of a big plan from a time plan", () => {
  it("makes the task in the big plan with its activities in the plan", async () => {
    expect(
      await expectPost(action, {
        path: PATH,
        form: {
          timePlanRefId: "tp",
          bigPlanRefId: "b",
          name: "Pack",
          eisen: Eisen.REGULAR,
          difficulty: Difficulty.EASY,
          timePlanActivityKind: TimePlanActivityKind.FINISH,
          timePlanActivityFeasability: TimePlanActivityFeasability.MUST_DO,
        },
        calls: "bigPlans.bigPlanCreateInboxTask",
        with: expect.objectContaining({
          big_plan_ref_id: "b",
          name: "Pack",
          time_plan_ref_id: "tp",
          time_plan_activity_kind: TimePlanActivityKind.FINISH,
          time_plan_activity_feasability: TimePlanActivityFeasability.MUST_DO,
        }),
        returns: { new_inbox_task: { ref_id: "i" } },
        to: null,
      }),
    ).toEqual({
      theType: "no-error-some-data",
      data: {
        new_inbox_task: { ref_id: "i" },
        new_time_plan_activity: null,
        new_big_plan_time_plan_activity: null,
        updated_big_plan_stats: null,
      },
    });
  });

  it("shows what the WebAPI refused", async () => {
    apiClient.bigPlans.bigPlanCreateInboxTask.mockRejectedValue(
      makeApiError(422, validationErrorBody("name", "Not allowed")),
    );

    expect(
      await action(
        actionArgs(PATH, {
          timePlanRefId: "tp",
          bigPlanRefId: "b",
          name: "Pack",
          eisen: Eisen.REGULAR,
          difficulty: Difficulty.EASY,
        }),
      ),
    ).toMatchObject({
      theType: "some-error-no-data",
    });
  });
});
