// @vitest-environment node
import { describe, expect, it, vi } from "vitest";

import { apiClient } from "#/core/testing/fake-api-client";
import { loaderArgs } from "#/core/testing/route-args";
import { noTagsOrContacts, withSummaries } from "#/core/testing/route-cases";
import { loader } from "#/core/apps/big_plans/routes/big-plans";

vi.mock(
  "#/core/infra/api-clients.server",
  () => import("#/core/testing/fake-api-clients-server"),
);

describe("the big plans page", () => {
  it("loads the big plans and the aspects", async () => {
    withSummaries([], { aspects: [{ ref_id: "a" }] });
    noTagsOrContacts();
    apiClient.bigPlans.bigPlanFind.mockResolvedValue({
      entries: [{ big_plan: { ref_id: "3" } }],
    } as never);

    expect(await loader(loaderArgs("/app/workspace/apps/big-plans"))).toEqual({
      bigPlans: [{ big_plan: { ref_id: "3" } }],
      allAspects: [{ ref_id: "a" }],
      allTags: [],
      allContacts: [],
    });
  });

  it("has no aspects without a life plan", async () => {
    withSummaries([], { aspects: null });
    noTagsOrContacts();
    apiClient.bigPlans.bigPlanFind.mockResolvedValue({ entries: [] } as never);

    expect(
      (await loader(loaderArgs("/app/workspace/apps/big-plans"))).allAspects,
    ).toBeUndefined();
  });
});
