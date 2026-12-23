// @vitest-environment node
import { describe, expect, it, vi } from "vitest";
import {
  makeApiError,
  validationErrorBody,
} from "@jupiter/core/testing/api-error";
import { apiClient } from "@jupiter/core/testing/fake-api-client";
import { actionArgs } from "@jupiter/core/testing/route-args";
import { expectPost } from "@jupiter/core/testing/route-cases";
import { NamedEntityTag } from "@jupiter/webapi-client";

import AccessForgetGrantRoute, {
  action,
} from "~/routes/app/workspace/core/access/forget-grant";

vi.mock(
  "@jupiter/core/infra/api-clients.server",
  () => import("@jupiter/core/testing/fake-api-clients-server"),
);

const PATH = "/app/workspace/core/access/forget-grant";
const FORM = {
  entityType: NamedEntityTag.DOC,
  entityRefId: "7",
  accessGrantRefId: "g",
};

describe("giving up a grant", () => {
  it("gives it up and leaves for where the form says", async () => {
    await expectPost(action, {
      path: PATH,
      form: { ...FORM, returnLocation: "/app/workspace/apps/docs" },
      calls: "application.removeGrantForEntity",
      with: {
        entity_type: NamedEntityTag.DOC,
        entity_ref_id: "7",
        access_grant_ref_id: "g",
      },
      to: "/app/workspace/apps/docs",
    });
  });

  it.each([
    undefined,
    "https://evil.example/app/",
    "/elsewhere",
    "/app/redirect?to=https://evil.example",
  ])("goes to the workspace rather than to %s", async (returnLocation) => {
    await expectPost(action, {
      path: PATH,
      form: returnLocation === undefined ? FORM : { ...FORM, returnLocation },
      calls: "application.removeGrantForEntity",
      with: expect.anything(),
      to: "/app/workspace",
    });
  });

  it("shows what the WebAPI refused", async () => {
    apiClient.application.removeGrantForEntity.mockRejectedValue(
      makeApiError(422, validationErrorBody("body", "Not allowed")),
    );

    expect(await action(actionArgs(PATH, FORM))).toMatchObject({
      theType: "some-error-no-data",
    });
  });

  it("shows nothing itself", () => {
    expect(AccessForgetGrantRoute()).toBeNull();
  });
});
