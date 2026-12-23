// @vitest-environment node
import { describe, expect, it, vi } from "vitest";

import { makeApiError } from "#/core/testing/api-error";
import { apiClient } from "#/core/testing/fake-api-client";
import { loaderArgs } from "#/core/testing/route-args";
import { loader } from "#/core/apps/time_plans/routes/time-plans/$id/new-big-plan-inbox-task";

vi.mock(
  "#/core/infra/api-clients.server",
  () => import("#/core/testing/fake-api-clients-server"),
);

const PATH =
  "/app/workspace/apps/time-plans/tp/new-big-plan-inbox-task?bigPlanRefId=b&parentActivityRefId=a";

describe("the page that makes a task of a big plan from a time plan", () => {
  it("loads the time plan and the big plan", async () => {
    apiClient.timePlans.timePlanLoad.mockResolvedValue({
      time_plan: { ref_id: "tp" },
    } as never);
    apiClient.bigPlans.bigPlanLoad.mockResolvedValue({
      big_plan: { ref_id: "b" },
    } as never);

    expect(await loader(loaderArgs(PATH, { id: "tp" }))).toEqual({
      bigPlan: { ref_id: "b" },
      timePlan: { ref_id: "tp" },
    });
  });

  it("is not found for a big plan that is not there", async () => {
    apiClient.timePlans.timePlanLoad.mockResolvedValue({
      time_plan: { ref_id: "tp" },
    } as never);
    apiClient.bigPlans.bigPlanLoad.mockRejectedValue(makeApiError(404));

    await expect(loader(loaderArgs(PATH, { id: "tp" }))).rejects.toMatchObject({
      status: 404,
    });
  });

  it("needs the big plan and the activity it goes under", async () => {
    await expect(
      loader(
        loaderArgs(
          "/app/workspace/apps/time-plans/tp/new-big-plan-inbox-task",
          { id: "tp" },
        ),
      ),
    ).rejects.toMatchObject({ status: 400 });
  });
});
