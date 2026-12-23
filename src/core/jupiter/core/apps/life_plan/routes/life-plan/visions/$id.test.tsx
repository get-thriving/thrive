// @vitest-environment node
import { describe, expect, it, vi } from "vitest";

import { makeApiError } from "#/core/testing/api-error";
import { apiClient } from "#/core/testing/fake-api-client";
import { loaderArgs } from "#/core/testing/route-args";
import { expectPost } from "#/core/testing/route-cases";
import {
  action,
  loader,
} from "#/core/apps/life_plan/routes/life-plan/visions/$id";

vi.mock(
  "#/core/infra/api-clients.server",
  () => import("#/core/testing/fake-api-clients-server"),
);

const PATH = "/app/workspace/apps/life-plan/visions/4";
const PARAMS = { id: "4" };

describe("the vision page", () => {
  it("loads the vision and its note", async () => {
    apiClient.lifePlan.visionLoad.mockResolvedValue({
      vision: { ref_id: "4" },
      note: { ref_id: "n" },
    } as never);

    expect(await loader(loaderArgs(PATH, PARAMS))).toEqual({
      vision: { ref_id: "4" },
      note: { ref_id: "n" },
    });
  });

  it("is not found for a vision that is not there", async () => {
    apiClient.lifePlan.visionLoad.mockRejectedValue(makeApiError(404));

    await expect(loader(loaderArgs(PATH, PARAMS))).rejects.toMatchObject({
      status: 404,
    });
  });

  it.each([
    ["mark-draft-as-active", "visionMarkDraftAsActive"],
    ["archive", "visionArchive"],
    ["remove", "visionRemove"],
  ])("does %s and goes back to the life plan", async (intent, method) => {
    await expectPost(action, {
      path: PATH,
      params: PARAMS,
      form: { intent },
      calls: `lifePlan.${method}`,
      with: { ref_id: "4" },
      to: "/app/workspace/apps/life-plan",
    });
  });
});
