// @vitest-environment node
import { describe, expect, it, vi } from "vitest";

import { makeApiError } from "#/core/testing/api-error";
import { apiClient } from "#/core/testing/fake-api-client";
import { loaderArgs } from "#/core/testing/route-args";
import { locationOf } from "#/core/testing/route-cases";
import { loader } from "#/core/apps/time_plans/routes/time-plans/no-parent/$id";

vi.mock(
  "#/core/infra/api-clients.server",
  () => import("#/core/testing/fake-api-clients-server"),
);

const PATH = "/app/workspace/apps/time-plans/no-parent/7";

describe("the address of an activity without its time plan", () => {
  it("goes to the activity inside its time plan", async () => {
    apiClient.timePlans.timePlanActivityLoadTarget.mockResolvedValue({
      time_plan_activity: { ref_id: "7", time_plan_ref_id: "tp" },
    } as never);

    expect(locationOf(await loader(loaderArgs(PATH, { id: "7" })))).toBe(
      "/app/workspace/apps/time-plans/tp/7",
    );
  });

  it("is not found for an activity that is not there", async () => {
    apiClient.timePlans.timePlanActivityLoadTarget.mockRejectedValue(
      makeApiError(404),
    );

    await expect(loader(loaderArgs(PATH, { id: "7" }))).rejects.toMatchObject({
      status: 404,
    });
  });
});
