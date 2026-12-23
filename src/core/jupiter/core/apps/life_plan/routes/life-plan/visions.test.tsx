// @vitest-environment node
import { describe, expect, it, vi } from "vitest";

import { apiClient } from "#/core/testing/fake-api-client";
import { loaderArgs } from "#/core/testing/route-args";
import {
  loader,
  shouldRevalidate,
} from "#/core/apps/life_plan/routes/life-plan/visions";

vi.mock(
  "#/core/infra/api-clients.server",
  () => import("#/core/testing/fake-api-clients-server"),
);

describe("the visions page", () => {
  it("loads the visions", async () => {
    apiClient.lifePlan.visionFind.mockResolvedValue({
      entries: [{ vision: { ref_id: "3" } }],
    } as never);

    expect(
      await loader(loaderArgs("/app/workspace/apps/life-plan/visions")),
    ).toEqual({ entries: [{ vision: { ref_id: "3" } }] });
  });

  it("always loads them again", () => {
    expect(shouldRevalidate({} as never)).toBe(true);
  });
});
