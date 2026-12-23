// @vitest-environment node
import { describe, expect, it, vi } from "vitest";
import {
  makeApiError,
  validationErrorBody,
} from "@jupiter/core/testing/api-error";
import { apiClient } from "@jupiter/core/testing/fake-api-client";
import { actionArgs } from "@jupiter/core/testing/route-args";
import { expectPost } from "@jupiter/core/testing/route-cases";

import AccessRejectAccessRoute, {
  action,
} from "~/routes/app/workspace/core/access/reject-access";

vi.mock(
  "@jupiter/core/infra/api-clients.server",
  () => import("@jupiter/core/testing/fake-api-clients-server"),
);

const PATH = "/app/workspace/core/access/reject-access";

describe("rejecting a request for access", () => {
  it("asks the WebAPI to do it", async () => {
    expect(
      await expectPost(action, {
        path: PATH,
        form: { accessRequestRefId: "5" },
        calls: "application.rejectAccessToEntity",
        with: { access_request_ref_id: "5" },
        to: null,
      }),
    ).toEqual({ theType: "no-error-no-data" });
  });

  it("refuses a form that does not say what to do", async () => {
    await expect(
      action(actionArgs(PATH, { accessRequestRefId: "" })),
    ).rejects.toMatchObject({
      status: 400,
    });
    expect(apiClient.application.rejectAccessToEntity).not.toHaveBeenCalled();
  });

  it("shows what the WebAPI refused", async () => {
    apiClient.application.rejectAccessToEntity.mockRejectedValue(
      makeApiError(422, validationErrorBody("body", "Not allowed")),
    );

    expect(
      await action(actionArgs(PATH, { accessRequestRefId: "5" })),
    ).toMatchObject({
      theType: "some-error-no-data",
    });
  });

  it("shows nothing itself", () => {
    expect(AccessRejectAccessRoute()).toBeNull();
  });
});
