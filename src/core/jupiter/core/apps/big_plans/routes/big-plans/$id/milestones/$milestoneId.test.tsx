// @vitest-environment node
import { describe, expect, it, vi } from "vitest";

import { makeApiError } from "#/core/testing/api-error";
import { apiClient } from "#/core/testing/fake-api-client";
import { loaderArgs } from "#/core/testing/route-args";
import { expectPost } from "#/core/testing/route-cases";
import {
  action,
  loader,
} from "#/core/apps/big_plans/routes/big-plans/$id/milestones/$milestoneId";

vi.mock(
  "#/core/infra/api-clients.server",
  () => import("#/core/testing/fake-api-clients-server"),
);

const PATH = "/app/workspace/apps/big-plans/3/milestones/m1";
const PARAMS = { id: "3", milestoneId: "m1" };
const BIG_PLAN = "/app/workspace/apps/big-plans/3";

describe("the milestone page", () => {
  it("loads the milestone", async () => {
    apiClient.bigPlans.bigPlanMilestoneLoad.mockResolvedValue({
      big_plan_milestone: { ref_id: "m1" },
    } as never);

    expect(await loader(loaderArgs(PATH, PARAMS))).toEqual({
      milestone: { ref_id: "m1" },
    });
  });

  it("is not found for a milestone that is not there", async () => {
    apiClient.bigPlans.bigPlanMilestoneLoad.mockRejectedValue(
      makeApiError(404),
    );

    await expect(loader(loaderArgs(PATH, PARAMS))).rejects.toMatchObject({
      status: 404,
    });
  });

  it("saves the milestone and goes back to the big plan", async () => {
    await expectPost(action, {
      path: PATH,
      params: PARAMS,
      form: { intent: "update", name: "Boxes packed", date: "2026-07-02" },
      calls: "bigPlans.bigPlanMilestoneUpdate",
      with: {
        ref_id: "m1",
        name: { should_change: true, value: "Boxes packed" },
        date: { should_change: true, value: "2026-07-02" },
      },
      to: BIG_PLAN,
    });
  });

  it.each([
    ["archive", "bigPlanMilestoneArchive"],
    ["remove", "bigPlanMilestoneRemove"],
  ])("does %s", async (intent, method) => {
    await expectPost(action, {
      path: PATH,
      params: PARAMS,
      form: { intent },
      calls: `bigPlans.${method}`,
      with: { ref_id: "m1" },
      to: BIG_PLAN,
    });
  });
});
