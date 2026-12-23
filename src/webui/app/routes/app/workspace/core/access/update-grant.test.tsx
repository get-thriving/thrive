// @vitest-environment node
import { describe, expect, it, vi } from "vitest";
import {
  makeApiError,
  validationErrorBody,
} from "@jupiter/core/testing/api-error";
import { apiClient } from "@jupiter/core/testing/fake-api-client";
import { actionArgs } from "@jupiter/core/testing/route-args";
import { expectPost } from "@jupiter/core/testing/route-cases";
import { AccessLevel, NamedEntityTag } from "@jupiter/webapi-client";

import AccessUpdateGrantRoute, {
  action,
} from "~/routes/app/workspace/core/access/update-grant";

vi.mock(
  "@jupiter/core/infra/api-clients.server",
  () => import("@jupiter/core/testing/fake-api-clients-server"),
);

const PATH = "/app/workspace/core/access/update-grant";

describe("changing a grant", () => {
  it("asks the WebAPI to do it", async () => {
    expect(
      await expectPost(action, {
        path: PATH,
        form: {
          entityType: NamedEntityTag.DOC,
          entityRefId: "7",
          accessGrantRefId: "g",
          accessLevel: AccessLevel.WRITER,
        },
        calls: "application.updateGrantForEntity",
        with: {
          entity_type: NamedEntityTag.DOC,
          entity_ref_id: "7",
          access_grant_ref_id: "g",
          access_level: AccessLevel.WRITER,
        },
        to: null,
      }),
    ).toEqual({ theType: "no-error-no-data" });
  });

  it("refuses a form that does not say what to do", async () => {
    await expect(
      action(
        actionArgs(PATH, {
          entityType: NamedEntityTag.DOC,
          entityRefId: "7",
          accessGrantRefId: "g",
          accessLevel: AccessLevel.OWNER,
        }),
      ),
    ).rejects.toMatchObject({
      status: 400,
    });
    expect(apiClient.application.updateGrantForEntity).not.toHaveBeenCalled();
  });

  it("shows what the WebAPI refused", async () => {
    apiClient.application.updateGrantForEntity.mockRejectedValue(
      makeApiError(422, validationErrorBody("body", "Not allowed")),
    );

    expect(
      await action(
        actionArgs(PATH, {
          entityType: NamedEntityTag.DOC,
          entityRefId: "7",
          accessGrantRefId: "g",
          accessLevel: AccessLevel.WRITER,
        }),
      ),
    ).toMatchObject({
      theType: "some-error-no-data",
    });
  });

  it("shows nothing itself", () => {
    expect(AccessUpdateGrantRoute()).toBeNull();
  });
});
