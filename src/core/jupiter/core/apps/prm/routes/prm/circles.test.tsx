// @vitest-environment node
import { describe, expect, it, vi } from "vitest";

import { apiClient } from "#/core/testing/fake-api-client";
import { loaderArgs } from "#/core/testing/route-args";
import { loader } from "#/core/apps/prm/routes/prm/circles";

vi.mock(
  "#/core/infra/api-clients.server",
  () => import("#/core/testing/fake-api-clients-server"),
);

describe("the circles page", () => {
  it("loads the circles", async () => {
    apiClient.prm.circleFind.mockResolvedValue({
      circles: [{ ref_id: "c1" }],
    } as never);

    expect(await loader(loaderArgs("/app/workspace/apps/prm/circles"))).toEqual(
      { circles: [{ ref_id: "c1" }] },
    );
  });
});
