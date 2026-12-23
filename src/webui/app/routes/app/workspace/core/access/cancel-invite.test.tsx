// @vitest-environment node
import { describe, expect, it, vi } from "vitest";
import {
  makeApiError,
  validationErrorBody,
} from "@jupiter/core/testing/api-error";
import { apiClient } from "@jupiter/core/testing/fake-api-client";
import { actionArgs } from "@jupiter/core/testing/route-args";
import { expectPost } from "@jupiter/core/testing/route-cases";

import AccessCancelInviteRoute, {
  action,
} from "~/routes/app/workspace/core/access/cancel-invite";

vi.mock(
  "@jupiter/core/infra/api-clients.server",
  () => import("@jupiter/core/testing/fake-api-clients-server"),
);

const PATH = "/app/workspace/core/access/cancel-invite";

describe("cancelling an invite", () => {
  it("asks the WebAPI to do it", async () => {
    expect(
      await expectPost(action, {
        path: PATH,
        form: { accessInviteRefId: "5" },
        calls: "application.cancelAccessInvite",
        with: { access_invite_ref_id: "5" },
        to: null,
      }),
    ).toEqual({ theType: "no-error-no-data" });
  });

  it("refuses a form that does not say what to do", async () => {
    await expect(
      action(actionArgs(PATH, { accessInviteRefId: "" })),
    ).rejects.toMatchObject({
      status: 400,
    });
    expect(apiClient.application.cancelAccessInvite).not.toHaveBeenCalled();
  });

  it("shows what the WebAPI refused", async () => {
    apiClient.application.cancelAccessInvite.mockRejectedValue(
      makeApiError(422, validationErrorBody("body", "Not allowed")),
    );

    expect(
      await action(actionArgs(PATH, { accessInviteRefId: "5" })),
    ).toMatchObject({
      theType: "some-error-no-data",
    });
  });

  it("shows nothing itself", () => {
    expect(AccessCancelInviteRoute()).toBeNull();
  });
});
