// @vitest-environment node
import {
  makeApiError,
  validationErrorBody,
} from "@jupiter/core/testing/api-error";
import { apiClient } from "@jupiter/core/testing/fake-api-client";
import { actionArgs } from "@jupiter/core/testing/route-args";
import { describe, expect, it, vi } from "vitest";

import { action } from "~/routes/app/workspace/core/access/accept-access";

vi.mock(
  "@jupiter/core/infra/api-clients.server",
  () => import("@jupiter/core/testing/fake-api-clients-server"),
);

const PATH = "/app/workspace/core/access/accept-access";

describe("the action that accepts a request for access", () => {
  it("accepts the request named in the form", async () => {
    apiClient.application.acceptAccessToEntity.mockResolvedValue(
      undefined as never,
    );

    const result = await action(actionArgs(PATH, { accessRequestRefId: "5" }));

    expect(apiClient.application.acceptAccessToEntity).toHaveBeenCalledWith({
      access_request_ref_id: "5",
    });
    expect(result).toEqual({ theType: "no-error-no-data" });
  });

  it("shows what the WebAPI refused", async () => {
    apiClient.application.acceptAccessToEntity.mockRejectedValue(
      makeApiError(422, validationErrorBody(null, "Not yours to accept")),
    );

    expect(
      await action(actionArgs(PATH, { accessRequestRefId: "5" })),
    ).toMatchObject({
      theType: "some-error-no-data",
      globalError: "Not yours to accept",
    });
  });

  it("refuses a form without a request", async () => {
    await expect(
      action(actionArgs(PATH, { accessRequestRefId: "" })),
    ).rejects.toMatchObject({ status: 400 });
    expect(apiClient.application.acceptAccessToEntity).not.toHaveBeenCalled();
  });
});
