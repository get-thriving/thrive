// @vitest-environment node
import { describe, expect, it, vi } from "vitest";

import { makeApiError } from "#/core/testing/api-error";
import { apiClient } from "#/core/testing/fake-api-client";
import { loaderArgs } from "#/core/testing/route-args";
import { expectPost } from "#/core/testing/route-cases";
import { action, loader } from "#/core/apps/prm/routes/prm/circles/$id";

vi.mock(
  "#/core/infra/api-clients.server",
  () => import("#/core/testing/fake-api-clients-server"),
);

const PATH = "/app/workspace/apps/prm/circles/c1";
const PARAMS = { id: "c1" };

describe("the circle page", () => {
  it("loads the circle", async () => {
    apiClient.prm.circleLoad.mockResolvedValue({
      circle: { ref_id: "c1" },
    } as never);

    expect(await loader(loaderArgs(PATH, PARAMS))).toEqual({
      circle: { ref_id: "c1" },
    });
  });

  it("is not found for a circle that is not there", async () => {
    apiClient.prm.circleLoad.mockRejectedValue(makeApiError(404));

    await expect(loader(loaderArgs(PATH, PARAMS))).rejects.toMatchObject({
      status: 404,
    });
  });

  it("renames the circle", async () => {
    await expectPost(action, {
      path: PATH,
      params: PARAMS,
      form: { intent: "update", name: "Friends" },
      calls: "prm.circleUpdate",
      with: { ref_id: "c1", name: { should_change: true, value: "Friends" } },
      to: PATH,
    });
  });

  it.each([
    ["archive", "circleArchive"],
    ["remove", "circleRemove"],
  ])("does %s", async (intent, method) => {
    await expectPost(action, {
      path: PATH,
      params: PARAMS,
      form: { intent },
      calls: `prm.${method}`,
      with: { ref_id: "c1" },
      to: "/app/workspace/apps/prm/circles",
    });
  });
});
