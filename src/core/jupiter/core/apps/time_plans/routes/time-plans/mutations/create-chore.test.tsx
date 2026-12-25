// @vitest-environment node
import { describe, expect, it, vi } from "vitest";
import {
  Difficulty,
  Eisen,
  RecurringTaskPeriod,
  TimePlanActivityFeasability,
  TimePlanActivityKind,
} from "@jupiter/webapi-client";

import { makeApiError, validationErrorBody } from "#/core/testing/api-error";
import { apiClient } from "#/core/testing/fake-api-client";
import { actionArgs } from "#/core/testing/route-args";
import { expectPost } from "#/core/testing/route-cases";
import { action } from "#/core/apps/time_plans/routes/time-plans/mutations/create-chore";

vi.mock(
  "#/core/infra/api-clients.server",
  () => import("#/core/testing/fake-api-clients-server"),
);

const PATH = "/app/workspace/apps/time-plans/mutations/create-chore";

describe("making a chore from a time plan", () => {
  it("makes the chore with its activity in the plan", async () => {
    expect(
      await expectPost(action, {
        path: PATH,
        form: {
          timePlanRefId: "tp",
          name: "Sweep",
          period: RecurringTaskPeriod.WEEKLY,
          eisen: Eisen.REGULAR,
          difficulty: Difficulty.EASY,
          timePlanActivityKind: TimePlanActivityKind.FINISH,
          timePlanActivityFeasability: TimePlanActivityFeasability.MUST_DO,
        },
        calls: "chores.choreCreate",
        with: expect.objectContaining({
          name: "Sweep",
          time_plan_ref_id: "tp",
          time_plan_activity_kind: TimePlanActivityKind.FINISH,
          time_plan_activity_feasability: TimePlanActivityFeasability.MUST_DO,
        }),
        returns: {
          new_chore: { ref_id: "c" },
          new_time_plan_activity: { ref_id: "a" },
        },
        to: null,
      }),
    ).toEqual({
      theType: "no-error-some-data",
      data: {
        new_chore: { ref_id: "c" },
        new_time_plan_activity: { ref_id: "a" },
      },
    });
  });

  it("gives no activity when the WebAPI made none", async () => {
    expect(
      await expectPost(action, {
        path: PATH,
        form: {
          timePlanRefId: "tp",
          name: "Sweep",
          period: RecurringTaskPeriod.WEEKLY,
          eisen: Eisen.REGULAR,
          difficulty: Difficulty.EASY,
        },
        calls: "chores.choreCreate",
        with: expect.objectContaining({ time_plan_ref_id: "tp" }),
        returns: { new_chore: { ref_id: "c" } },
        to: null,
      }),
    ).toEqual({
      theType: "no-error-some-data",
      data: { new_chore: { ref_id: "c" }, new_time_plan_activity: null },
    });
  });

  it("shows what the WebAPI refused", async () => {
    apiClient.chores.choreCreate.mockRejectedValue(
      makeApiError(422, validationErrorBody("name", "Not allowed")),
    );

    expect(
      await action(
        actionArgs(PATH, {
          timePlanRefId: "tp",
          name: "Sweep",
          period: RecurringTaskPeriod.WEEKLY,
          eisen: Eisen.REGULAR,
          difficulty: Difficulty.EASY,
        }),
      ),
    ).toMatchObject({
      theType: "some-error-no-data",
    });
  });
});
