// @vitest-environment node
import { describe, expect, it, vi } from "vitest";
import { makeApiError } from "@jupiter/core/testing/api-error";
import { apiClient } from "@jupiter/core/testing/fake-api-client";
import { loaderArgs } from "@jupiter/core/testing/route-args";

import { loader } from "~/routes/app/workspace/admin/license/$id";

vi.mock(
  "@jupiter/core/infra/api-clients.server",
  () => import("@jupiter/core/testing/fake-api-clients-server"),
);

const PATH = "/app/workspace/admin/license/l";

describe("a license of the instance", () => {
  it("loads it", async () => {
    apiClient.admin.adminLoadLicense.mockResolvedValue({
      license: { ref_id: "l" },
    } as never);

    expect(await loader(loaderArgs(PATH, { id: "l" }))).toEqual({
      license: { ref_id: "l" },
    });
    expect(apiClient.admin.adminLoadLicense).toHaveBeenCalledWith({
      ref_id: "l",
    });
  });

  it("is not found for one that is not there", async () => {
    apiClient.admin.adminLoadLicense.mockRejectedValue(makeApiError(404));

    await expect(loader(loaderArgs(PATH, { id: "l" }))).rejects.toMatchObject({
      status: 404,
    });
  });
});
