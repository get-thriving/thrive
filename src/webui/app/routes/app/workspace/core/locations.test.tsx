// @vitest-environment node
import { describe, expect, it, vi } from "vitest";
import { apiClient } from "@jupiter/core/testing/fake-api-client";
import { loaderArgs } from "@jupiter/core/testing/route-args";

import { loader } from "~/routes/app/workspace/core/locations";

vi.mock(
  "@jupiter/core/infra/api-clients.server",
  () => import("@jupiter/core/testing/fake-api-clients-server"),
);

describe("the locations list", () => {
  it("loads the locations that are not archived", async () => {
    apiClient.locations.locationFind.mockResolvedValue({
      locations: [{ ref_id: "1" }],
    } as never);

    expect(await loader(loaderArgs("/app/workspace/core/locations"))).toEqual({
      locations: [{ ref_id: "1" }],
    });
    expect(apiClient.locations.locationFind).toHaveBeenCalledWith({
      allow_archived: false,
    });
  });
});
