// @vitest-environment node
import { describe, expect, it, vi } from "vitest";
import { apiClient } from "@jupiter/core/testing/fake-api-client";
import { loaderArgs } from "@jupiter/core/testing/route-args";

import { loader } from "~/routes/app/workspace/access";

vi.mock(
  "@jupiter/core/infra/api-clients.server",
  () => import("@jupiter/core/testing/fake-api-clients-server"),
);

describe("the access page", () => {
  it("loads the apps let in, the MCP keys and the API keys", async () => {
    apiClient.auth.oAuthGrantFind.mockResolvedValue({
      oauth_grants: [{ ref_id: "g" }],
    } as never);
    apiClient.mcpKey.mCpKeyFind.mockResolvedValue({
      mcp_keys: [{ ref_id: "m" }],
    } as never);
    apiClient.apiKey.aPiKeyFind.mockResolvedValue({
      api_keys: [{ ref_id: "a" }],
    } as never);

    expect(await loader(loaderArgs("/app/workspace/access"))).toEqual({
      oauthGrants: [{ ref_id: "g" }],
      mcpKeys: [{ ref_id: "m" }],
      apiKeys: [{ ref_id: "a" }],
    });
    for (const find of [
      apiClient.auth.oAuthGrantFind,
      apiClient.mcpKey.mCpKeyFind,
      apiClient.apiKey.aPiKeyFind,
    ]) {
      expect(find).toHaveBeenCalledWith({ allow_archived: false });
    }
  });
});
