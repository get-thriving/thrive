// @vitest-environment node
import { describe, expect, it, vi } from "vitest";
import { makeApiError } from "@jupiter/core/testing/api-error";
import { apiClient } from "@jupiter/core/testing/fake-api-client";
import { actionArgs, loaderArgs } from "@jupiter/core/testing/route-args";
import { expectPost } from "@jupiter/core/testing/route-cases";

import {
  action,
  loader,
} from "~/routes/app/workspace/access/connected-apps/$id";

vi.mock(
  "@jupiter/core/infra/api-clients.server",
  () => import("@jupiter/core/testing/fake-api-clients-server"),
);

const PATH = "/app/workspace/access/connected-apps/g";
const PARAMS = { id: "g" };

describe("the page of an app one let in", () => {
  it("loads the grant, archived or not", async () => {
    apiClient.auth.oAuthGrantLoad.mockResolvedValue({
      oauth_grant: { ref_id: "g" },
    } as never);

    expect(await loader(loaderArgs(PATH, PARAMS))).toEqual({
      oauthGrant: { ref_id: "g" },
    });
    expect(apiClient.auth.oAuthGrantLoad).toHaveBeenCalledWith({
      ref_id: "g",
      allow_archived: true,
    });
  });

  it("is not found for a grant that is not there", async () => {
    apiClient.auth.oAuthGrantLoad.mockRejectedValue(makeApiError(404));

    await expect(loader(loaderArgs(PATH, PARAMS))).rejects.toMatchObject({
      status: 404,
    });
  });

  it("takes the app's access away and goes back to the access page", async () => {
    await expectPost(action, {
      path: PATH,
      params: PARAMS,
      form: { intent: "revoke" },
      calls: "auth.oAuthGrantArchive",
      with: { ref_id: "g" },
      to: "/app/workspace/access",
    });
  });

  it("refuses an intent it does not know", async () => {
    await expect(
      action(actionArgs(PATH, { intent: "extend" }, PARAMS)),
    ).rejects.toMatchObject({ status: 400 });
  });
});
