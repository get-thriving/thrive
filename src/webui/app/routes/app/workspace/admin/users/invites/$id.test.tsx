// @vitest-environment node
import { describe, expect, it, vi } from "vitest";
import { makeApiError } from "@jupiter/core/testing/api-error";
import { apiClient } from "@jupiter/core/testing/fake-api-client";
import { loaderArgs } from "@jupiter/core/testing/route-args";
import { expectPost } from "@jupiter/core/testing/route-cases";

import { action, loader } from "~/routes/app/workspace/admin/users/invites/$id";

vi.mock(
  "@jupiter/core/infra/api-clients.server",
  () => import("@jupiter/core/testing/fake-api-clients-server"),
);

vi.mock("~/logic/config.server", () => ({
  SERVICE_PROPERTIES: { webUiUrl: "https://app.example.com//" },
}));

const PATH = "/app/workspace/admin/users/invites/i";
const PARAMS = { id: "i" };

describe("an invite to the instance", () => {
  it("loads it with the link to send", async () => {
    apiClient.admin.adminLoadInvite.mockResolvedValue({
      invite: { ref_id: "i", external_id: "a b&c" },
      invite_path: "/app/lifecycle/init/local/create-user-invite",
    } as never);

    expect(await loader(loaderArgs(PATH, PARAMS))).toEqual({
      invite: { ref_id: "i", external_id: "a b&c" },
      inviteLink:
        "https://app.example.com/app/lifecycle/init/local/create-user-invite?invite=a%20b%26c",
    });
  });

  it("revokes it and stays on it", async () => {
    await expectPost(action, {
      path: PATH,
      params: PARAMS,
      form: { intent: "revoke" },
      calls: "admin.adminRevokeInvite",
      with: { ref_id: "i" },
      to: PATH,
    });
  });

  it("is not found for an invite that is not there", async () => {
    apiClient.admin.adminLoadInvite.mockRejectedValue(makeApiError(404));

    await expect(loader(loaderArgs(PATH, PARAMS))).rejects.toMatchObject({
      status: 404,
    });
  });
});
