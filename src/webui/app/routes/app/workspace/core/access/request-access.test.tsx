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

import AccessRequestAccessRoute, {
  action,
} from "~/routes/app/workspace/core/access/request-access";

vi.mock(
  "@jupiter/core/infra/api-clients.server",
  () => import("@jupiter/core/testing/fake-api-clients-server"),
);

const PATH = "/app/workspace/core/access/request-access";

describe("asking for access", () => {
  it("asks the WebAPI to do it", async () => {
    expect(
      await expectPost(action, {
        path: PATH,
        form: {
          entityType: NamedEntityTag.DOC,
          entityRefId: "7",
          accessLevel: AccessLevel.COMMENTER,
        },
        calls: "application.requestAccessToEntity",
        with: {
          entity_type: NamedEntityTag.DOC,
          entity_ref_id: "7",
          access_level: AccessLevel.COMMENTER,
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
          accessLevel: AccessLevel.OWNER,
        }),
      ),
    ).rejects.toMatchObject({
      status: 400,
    });
    expect(apiClient.application.requestAccessToEntity).not.toHaveBeenCalled();
  });

  it("shows what the WebAPI refused", async () => {
    apiClient.application.requestAccessToEntity.mockRejectedValue(
      makeApiError(422, validationErrorBody("body", "Not allowed")),
    );

    expect(
      await action(
        actionArgs(PATH, {
          entityType: NamedEntityTag.DOC,
          entityRefId: "7",
          accessLevel: AccessLevel.COMMENTER,
        }),
      ),
    ).toMatchObject({
      theType: "some-error-no-data",
    });
  });

  it("shows nothing itself", () => {
    expect(AccessRequestAccessRoute()).toBeNull();
  });
});
