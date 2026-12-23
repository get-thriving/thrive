// @vitest-environment node
import { describe, expect, it, vi } from "vitest";

import { makeApiError, validationErrorBody } from "#/core/testing/api-error";
import { apiClient } from "#/core/testing/fake-api-client";
import { actionArgs } from "#/core/testing/route-args";
import { expectPost, locationOf } from "#/core/testing/route-cases";
import { CREATE_AND_ANOTHER_INTENT } from "#/core/infra/create-and-another";
import { action } from "#/core/apps/big_plans/routes/big-plans/$id/milestones/new";

vi.mock(
  "#/core/infra/api-clients.server",
  () => import("#/core/testing/fake-api-clients-server"),
);

const PATH = "/app/workspace/apps/big-plans/3/milestones/new";
const PARAMS = { id: "3" };
const FORM = { name: "Boxes packed", date: "2026-07-01" };

describe("the new milestone page", () => {
  it("adds the milestone to the big plan and opens it", async () => {
    await expectPost(action, {
      path: PATH,
      params: PARAMS,
      form: FORM,
      calls: "bigPlans.bigPlanMilestoneCreate",
      with: { big_plan_ref_id: "3", date: "2026-07-01", name: "Boxes packed" },
      returns: { new_big_plan_milestone: { ref_id: "m1" } },
      to: "/app/workspace/apps/big-plans/3/milestones/m1",
    });
  });

  it("comes back to add another", async () => {
    apiClient.bigPlans.bigPlanMilestoneCreate.mockResolvedValue({
      new_big_plan_milestone: { ref_id: "m1" },
    } as never);

    const result = await action(
      actionArgs(PATH, { intent: CREATE_AND_ANOTHER_INTENT, ...FORM }, PARAMS),
    );

    expect(locationOf(result)).toMatch(/milestones\/new\?/u);
  });

  it("shows what the WebAPI refused", async () => {
    apiClient.bigPlans.bigPlanMilestoneCreate.mockRejectedValue(
      makeApiError(422, validationErrorBody("date", "After the plan")),
    );

    expect(await action(actionArgs(PATH, FORM, PARAMS))).toMatchObject({
      theType: "some-error-no-data",
    });
  });
});
