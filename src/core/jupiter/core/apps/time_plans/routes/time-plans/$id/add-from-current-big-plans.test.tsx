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
import { expectPost, withSummaries } from "#/core/testing/route-cases";
import {
  action,
  loader,
} from "#/core/apps/time_plans/routes/time-plans/$id/add-from-current-big-plans";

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
  "/app/workspace/apps/time-plans/tp/add-from-current-big-plans?time-plan%5Bview%5D=calendar";

describe("adding the current big plans to a time plan", () => {
  it("loads the plan, the big plans and the aspects", async () => {
    withSummaries([], { aspects: [{ ref_id: "1" }] });
    withTimePlan();
    apiClient.bigPlans.bigPlanFind.mockResolvedValue({
      entries: [{ ref_id: "e" }],
    } as never);

    expect(await loader(loaderArgs(PATH, PARAMS))).toEqual({
      allAspects: [{ ref_id: "1" }],
      timePlan: { ref_id: "tp", period: RecurringTaskPeriod.WEEKLY },
      activities: [{ ref_id: "a" }],
      bigPlans: [{ ref_id: "e" }],
    });
  });

  it("is not found for a plan that is not there", async () => {
    withSummaries();
    apiClient.timePlans.timePlanLoad.mockRejectedValue(makeApiError(404));
    apiClient.bigPlans.bigPlanFind.mockResolvedValue({ entries: [] } as never);

    await expect(loader(loaderArgs(PATH, PARAMS))).rejects.toMatchObject({
      status: 404,
    });
  });

  it.each([
    ["add", false],
    ["add-and-override", true],
  ])("does %s, overriding the dates: %s", async (intent, override) => {
    await expectPost(action, {
      path: PATH,
      params: PARAMS,
      form: { intent, targetBigPlanRefIds: "x,y", ...PICK },
      calls: "timePlans.timePlanAssociateWithBigPlans",
      with: {
        ref_id: "tp",
        big_plan_ref_ids: ["x", "y"],
        override_existing_dates: override,
        ...PICK,
      },
      to: "/app/workspace/apps/time-plans/tp?time-plan%5Bview%5D=calendar",
    });
  });

  it("shows what the WebAPI refused", async () => {
    apiClient.timePlans.timePlanAssociateWithBigPlans.mockRejectedValue(
      makeApiError(422, validationErrorBody("ref_id", "Not allowed")),
    );

    expect(
      await action(
        actionArgs(
          PATH,
          { intent: "add", targetBigPlanRefIds: "x", ...PICK },
          PARAMS,
        ),
      ),
    ).toMatchObject({
      theType: "some-error-no-data",
    });
  });
});
