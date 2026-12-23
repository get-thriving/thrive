// @vitest-environment node
import { describe, expect, it, vi } from "vitest";
import { makeApiError } from "@jupiter/core/testing/api-error";
import { apiClient } from "@jupiter/core/testing/fake-api-client";
import { loaderArgs } from "@jupiter/core/testing/route-args";
import { expectPost } from "@jupiter/core/testing/route-cases";

import {
  action,
  loader,
} from "~/routes/app/workspace/core/collaboration/invites/$id";

vi.mock(
  "@jupiter/core/infra/api-clients.server",
  () => import("@jupiter/core/testing/fake-api-clients-server"),
);

const PATH = "/app/workspace/core/collaboration/invites/i";
const PARAMS = { id: "i" };

describe("an invite", () => {
  it("loads the invite, its grant, what it is for and whose it is", async () => {
    apiClient.application.accessInviteLoad.mockResolvedValue({
      access_invite: { ref_id: "i" },
      access_grant: { ref_id: "g" },
      entity: { ref_id: "7" },
      owner: { ref_id: "ada" },
      can_cancel: false,
    } as never);

    expect(await loader(loaderArgs(PATH, PARAMS))).toEqual({
      accessInvite: { ref_id: "i" },
      accessGrant: { ref_id: "g" },
      entity: { ref_id: "7" },
      owner: { ref_id: "ada" },
      canCancel: false,
    });
  });

  it("is not found for an invite that is not there", async () => {
    apiClient.application.accessInviteLoad.mockRejectedValue(makeApiError(404));

    await expect(loader(loaderArgs(PATH, PARAMS))).rejects.toMatchObject({
      status: 404,
    });
  });

  it.each([
    ["acknowledge", "acknowledgeAccessInvite"],
    ["cancel", "cancelAccessInvite"],
  ])("does %s and goes back to the collaborations", async (intent, method) => {
    await expectPost(action, {
      path: PATH,
      params: PARAMS,
      form: { intent },
      calls: `application.${method}`,
      with: { access_invite_ref_id: "i" },
      to: "/app/workspace/core/collaboration",
    });
  });
});
