// @vitest-environment node
import { describe, expect, it, vi } from "vitest";

import { makeApiError } from "#/core/testing/api-error";
import { apiClient } from "#/core/testing/fake-api-client";
import { loaderArgs } from "#/core/testing/route-args";
import { loader } from "#/core/apps/docs/routes/docs/$dirId/doc/new";

vi.mock(
  "#/core/infra/api-clients.server",
  () => import("#/core/testing/fake-api-clients-server"),
);

const PATH = "/app/workspace/apps/docs/7/doc/new";

describe("the new doc page", () => {
  it("checks the folder is there and puts the doc in it", async () => {
    apiClient.docs.dirLoad.mockResolvedValue({ dir: { ref_id: "7" } } as never);

    expect(await loader(loaderArgs(PATH, { dirId: "7" }))).toEqual({
      parentDirRefId: "7",
      dirId: "7",
    });
  });

  it("is not found for a folder that is not there", async () => {
    apiClient.docs.dirLoad.mockRejectedValue(makeApiError(404));

    await expect(
      loader(loaderArgs(PATH, { dirId: "7" })),
    ).rejects.toMatchObject({ status: 404 });
  });
});
