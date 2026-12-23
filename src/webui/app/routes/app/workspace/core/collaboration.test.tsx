// @vitest-environment node
import { describe, expect, it, vi } from "vitest";
import {
  makeApiError,
  validationErrorBody,
} from "@jupiter/core/testing/api-error";
import { apiClient } from "@jupiter/core/testing/fake-api-client";
import { actionArgs, loaderArgs } from "@jupiter/core/testing/route-args";
import { expectPost } from "@jupiter/core/testing/route-cases";

import { action, loader } from "~/routes/app/workspace/core/collaboration";

vi.mock(
  "@jupiter/core/infra/api-clients.server",
  () => import("@jupiter/core/testing/fake-api-clients-server"),
);

const PATH = "/app/workspace/core/collaboration";

describe("the collaboration page", () => {
  it("loads the invites, the grants both ways and the requests", async () => {
    apiClient.application.findCollaborations.mockResolvedValue({
      invites: [{ ref_id: "i" }],
      shared_with_me: [{ ref_id: "g1" }],
      shared_by_me: [{ ref_id: "g2" }],
      incoming_requests: [{ ref_id: "r1" }],
      outgoing_requests: [{ ref_id: "r2" }],
      users: [{ ref_id: "bob" }],
    } as never);

    expect(await loader(loaderArgs(PATH))).toEqual({
      invites: [{ ref_id: "i" }],
      sharedWithMe: [{ ref_id: "g1" }],
      sharedByMe: [{ ref_id: "g2" }],
      incomingRequests: [{ ref_id: "r1" }],
      outgoingRequests: [{ ref_id: "r2" }],
      users: [{ ref_id: "bob" }],
    });
    expect(apiClient.application.findCollaborations).toHaveBeenCalledWith({
      allow_archived: false,
    });
  });

  it.each([
    [
      "acknowledge-invite",
      "accessInviteRefId",
      "acknowledgeAccessInvite",
      "access_invite_ref_id",
    ],
    [
      "cancel-invite",
      "accessInviteRefId",
      "cancelAccessInvite",
      "access_invite_ref_id",
    ],
    [
      "accept",
      "accessRequestRefId",
      "acceptAccessToEntity",
      "access_request_ref_id",
    ],
    [
      "reject",
      "accessRequestRefId",
      "rejectAccessToEntity",
      "access_request_ref_id",
    ],
  ])("does %s and stays on the page", async (intent, field, method, wire) => {
    expect(
      await expectPost(action, {
        path: PATH,
        form: { intent, [field]: "5" },
        calls: `application.${method}`,
        with: { [wire]: "5" },
        to: null,
      }),
    ).toEqual({ ok: true });
  });

  it("refuses a form that does not say which", async () => {
    await expect(
      action(actionArgs(PATH, { intent: "accept", accessRequestRefId: "" })),
    ).rejects.toMatchObject({ status: 400 });
  });

  it("shows what the WebAPI refused", async () => {
    apiClient.application.acceptAccessToEntity.mockRejectedValue(
      makeApiError(409, validationErrorBody("body", "Already accepted")),
    );

    expect(
      await action(
        actionArgs(PATH, { intent: "accept", accessRequestRefId: "5" }),
      ),
    ).toMatchObject({ theType: "some-error-no-data" });
  });
});
