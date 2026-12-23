// @vitest-environment node
import { describe, expect, it, vi } from "vitest";
import { apiClient } from "@jupiter/core/testing/fake-api-client";
import { loaderArgs } from "@jupiter/core/testing/route-args";
import { expectPost } from "@jupiter/core/testing/route-cases";

import {
  action,
  loader,
} from "~/routes/app/workspace/core/collaboration/requests/to-me/$id";

vi.mock(
  "@jupiter/core/infra/api-clients.server",
  () => import("@jupiter/core/testing/fake-api-clients-server"),
);

const PATH = "/app/workspace/core/collaboration/requests/to-me/r";
const PARAMS = { id: "r" };

describe("a request for access one got", () => {
  it.each([
    [true, false],
    [false, true],
  ])(
    "loads a request one can accept (%s) or reject (%s)",
    async (canAccept, canReject) => {
      apiClient.application.accessRequestLoad.mockResolvedValue({
        access_request: { ref_id: "r" },
        entity: { ref_id: "7" },
        requester: { ref_id: "bob" },
        can_accept: canAccept,
        can_reject: canReject,
      } as never);

      expect(await loader(loaderArgs(PATH, PARAMS))).toEqual({
        accessRequest: { ref_id: "r" },
        entity: { ref_id: "7" },
        requester: { ref_id: "bob" },
        canAccept,
        canReject,
      });
    },
  );

  it("is not found for a request one can do nothing with", async () => {
    apiClient.application.accessRequestLoad.mockResolvedValue({
      can_accept: false,
      can_reject: false,
    } as never);

    await expect(loader(loaderArgs(PATH, PARAMS))).rejects.toMatchObject({
      status: 404,
    });
  });

  it.each([
    ["accept", "acceptAccessToEntity"],
    ["reject", "rejectAccessToEntity"],
  ])("does %s and goes back to the collaborations", async (intent, method) => {
    await expectPost(action, {
      path: PATH,
      params: PARAMS,
      form: { intent },
      calls: `application.${method}`,
      with: { access_request_ref_id: "r" },
      to: "/app/workspace/core/collaboration",
    });
  });
});
