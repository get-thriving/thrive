// @vitest-environment node
import { describe, expect, it, vi } from "vitest";
import { WorkspaceFeature } from "@jupiter/webapi-client";

import { apiClient } from "#/core/testing/fake-api-client";
import { loaderArgs } from "#/core/testing/route-args";
import { withSummaries } from "#/core/testing/route-cases";
import { loader } from "#/core/apps/life_plan/routes/life-plan/history-of-work";

vi.mock(
  "#/core/infra/api-clients.server",
  () => import("#/core/testing/fake-api-clients-server"),
);

const PATH = "/app/workspace/apps/life-plan/history-of-work";

function withWork() {
  apiClient.bigPlans.bigPlanFind.mockResolvedValue({
    entries: [{ big_plan: { ref_id: "b" } }],
  } as never);
  apiClient.habits.habitFind.mockResolvedValue({
    entries: [{ habit: { ref_id: "h" } }],
  } as never);
  apiClient.chores.choreFind.mockResolvedValue({
    entries: [{ chore: { ref_id: "c" } }],
  } as never);
}

describe("the history of work page", () => {
  it("loads the big plans, habits and chores with the life plan", async () => {
    withSummaries([], { aspects: [{ ref_id: "1" }], goals: [{ ref_id: "g" }] });
    withWork();

    expect(await loader(loaderArgs(PATH))).toEqual({
      aspects: [{ ref_id: "1" }],
      goals: [{ ref_id: "g" }],
      bigPlanEntries: [{ big_plan: { ref_id: "b" } }],
      habitEntries: [{ habit: { ref_id: "h" } }],
      choreEntries: [{ chore: { ref_id: "c" } }],
    });
  });

  it("asks only for the work the workspace has on", async () => {
    withSummaries([
      WorkspaceFeature.BIG_PLANS,
      WorkspaceFeature.HABITS,
      WorkspaceFeature.CHORES,
    ]);
    withWork();

    expect(await loader(loaderArgs(PATH))).toMatchObject({
      bigPlanEntries: [],
      habitEntries: [],
      choreEntries: [],
    });
    expect(apiClient.bigPlans.bigPlanFind).not.toHaveBeenCalled();
    expect(apiClient.habits.habitFind).not.toHaveBeenCalled();
    expect(apiClient.chores.choreFind).not.toHaveBeenCalled();
  });
});
