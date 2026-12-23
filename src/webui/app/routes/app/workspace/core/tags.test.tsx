// @vitest-environment node
import { describe, expect, it, vi } from "vitest";
import { apiClient } from "@jupiter/core/testing/fake-api-client";
import { loaderArgs } from "@jupiter/core/testing/route-args";

import { loader } from "~/routes/app/workspace/core/tags";

vi.mock(
  "@jupiter/core/infra/api-clients.server",
  () => import("@jupiter/core/testing/fake-api-clients-server"),
);

describe("the tags list", () => {
  it("loads the tags that are not archived", async () => {
    apiClient.tags.tagFind.mockResolvedValue({
      tags: [{ ref_id: "1" }],
    } as never);

    expect(await loader(loaderArgs("/app/workspace/core/tags"))).toEqual({
      tags: [{ ref_id: "1" }],
    });
    expect(apiClient.tags.tagFind).toHaveBeenCalledWith({
      allow_archived: false,
    });
  });
});
