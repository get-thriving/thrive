// @vitest-environment node
import { describe, expect, it, vi } from "vitest";
import { apiClient } from "@jupiter/core/testing/fake-api-client";
import { loaderArgs } from "@jupiter/core/testing/route-args";
import { expectPost } from "@jupiter/core/testing/route-cases";

import {
  action,
  loader,
} from "~/routes/app/workspace/core/collaboration/requests/from-me/$id";

vi.mock(
  "@jupiter/core/infra/api-clients.server",
  () => import("@jupiter/core/testing/fake-api-clients-server"),
);

const PATH = "/app/workspace/core/collaboration/requests/from-me/r";
const PARAMS = { id: "r" };

describe("a request for access one made", () => {
  it("loads the request, what it is for and whose it is", async () => {
    apiClient.application.accessRequestLoad.mockResolvedValue({
      access_request: { ref_id: "r" },
      entity: { ref_id: "7" },
      owner: { ref_id: "ada" },
      can_cancel: true,
    } as never);

    expect(await loader(loaderArgs(PATH, PARAMS))).toEqual({
      accessRequest: { ref_id: "r" },
      entity: { ref_id: "7" },
      owner: { ref_id: "ada" },
      canCancel: true,
    });
  });

  it("is not found for a request one cannot cancel", async () => {
    apiClient.application.accessRequestLoad.mockResolvedValue({
      can_cancel: false,
    } as never);

    await expect(loader(loaderArgs(PATH, PARAMS))).rejects.toMatchObject({
      status: 404,
    });
  });

  it("cancels the request and goes back to the collaborations", async () => {
    await expectPost(action, {
      path: PATH,
      params: PARAMS,
      form: { intent: "cancel" },
      calls: "application.cancelAccessToEntity",
      with: { access_request_ref_id: "r" },
      to: "/app/workspace/core/collaboration",
    });
  });
});
