// @vitest-environment node
import { describe, expect, it, vi } from "vitest";
import { makeApiError } from "@jupiter/core/testing/api-error";
import { apiClient } from "@jupiter/core/testing/fake-api-client";
import { loaderArgs } from "@jupiter/core/testing/route-args";

import { loader } from "~/routes/app/workspace/admin";

vi.mock(
  "@jupiter/core/infra/api-clients.server",
  () => import("@jupiter/core/testing/fake-api-clients-server"),
);

describe("the admin section", () => {
  it("opens for an admin", async () => {
    apiClient.admin.adminFindInvites.mockResolvedValue({
      invites: [],
    } as never);

    expect(await loader(loaderArgs("/app/workspace/admin"))).toEqual({});
  });

  it("is closed to one who is not an admin", async () => {
    apiClient.admin.adminFindInvites.mockRejectedValue(makeApiError(406));

    // As a place that isn't there for them, not as a failure of the server.
    await expect(
      loader(loaderArgs("/app/workspace/admin")),
    ).rejects.toMatchObject({ status: 404 });
  });
});
