// @vitest-environment node
import { describe, expect, it, vi } from "vitest";

import DocsRootRedirect, {
  loader,
} from "#/core/apps/docs/routes/docs/root-redirect";
import { apiClient } from "#/core/testing/fake-api-client";
import { loaderArgs } from "#/core/testing/route-args";

vi.mock(
  "#/core/infra/api-clients.server",
  () => import("#/core/testing/fake-api-clients-server"),
);

describe("the docs root", () => {
  it("redirects to the root directory", async () => {
    apiClient.application.getSummaries.mockResolvedValue({
      root_dir: { ref_id: "42" },
    } as never);

    const response = await loader(loaderArgs("/app/workspace/apps/docs"));

    expect(response.status).toBe(302);
    expect(response.headers.get("Location")).toBe(
      "/app/workspace/apps/docs/42",
    );
  });

  it("fails when the workspace has no root directory", async () => {
    apiClient.application.getSummaries.mockResolvedValue({} as never);

    await expect(
      loader(loaderArgs("/app/workspace/apps/docs")),
    ).rejects.toMatchObject({ status: 500 });
  });

  it("shows nothing itself", () => {
    expect(DocsRootRedirect()).toBeNull();
  });
});
