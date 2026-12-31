// @vitest-environment node
import { describe, expect, it, vi } from "vitest";

import { apiClient } from "#/core/testing/fake-api-client";
import { loaderArgs } from "#/core/testing/route-args";
import { locationOf } from "#/core/testing/route-cases";
import { loader } from "#/core/apps/life_plan/routes/life-plan/visions/new-draft";

vi.mock(
  "#/core/infra/api-clients.server",
  () => import("#/core/testing/fake-api-clients-server"),
);

describe("the page that starts a new vision", () => {
  it("makes a draft and opens it", async () => {
    apiClient.lifePlan.visionCreateDraft.mockResolvedValue({
      vision: { ref_id: "4" },
    } as never);

    const result = await loader(
      loaderArgs("/app/workspace/apps/life-plan/visions/new-draft"),
    );

    expect(apiClient.lifePlan.visionCreateDraft).toHaveBeenCalledWith({});
    expect(locationOf(result)).toBe("/app/workspace/apps/life-plan/visions/4");
  });
});
