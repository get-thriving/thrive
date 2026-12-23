// @vitest-environment node
import { describe, expect, it, vi } from "vitest";

import { apiClient } from "#/core/testing/fake-api-client";
import { loaderArgs } from "#/core/testing/route-args";
import { withSummaries } from "#/core/testing/route-cases";
import { loader } from "#/core/apps/life_plan/routes/life-plan/goals";

vi.mock(
  "#/core/infra/api-clients.server",
  () => import("#/core/testing/fake-api-clients-server"),
);

describe("the goals page", () => {
  it("loads the goals and the tags", async () => {
    withSummaries([], { aspects: [{ ref_id: "2" }] });
    apiClient.lifePlan.goalFind.mockResolvedValue({
      entries: [{ goal: { ref_id: "5" } }],
    } as never);
    apiClient.tags.tagFind.mockResolvedValue({
      tags: [{ ref_id: "t" }],
    } as never);

    expect(
      await loader(loaderArgs("/app/workspace/apps/life-plan/goals")),
    ).toMatchObject({
      entries: [{ goal: { ref_id: "5" } }],
      allTags: [{ ref_id: "t" }],
    });
  });
});
