// @vitest-environment node
import { describe, expect, it, vi } from "vitest";
import {
  makeApiError,
  validationErrorBody,
} from "@jupiter/core/testing/api-error";
import { apiClient } from "@jupiter/core/testing/fake-api-client";
import { actionArgs, loaderArgs } from "@jupiter/core/testing/route-args";
import { expectPost } from "@jupiter/core/testing/route-cases";
import { AccessLevel, NamedEntityTag } from "@jupiter/webapi-client";

import {
  action,
  loader,
} from "~/routes/app/workspace/core/collaboration/grants/from-me/$id";

vi.mock(
  "@jupiter/core/infra/api-clients.server",
  () => import("@jupiter/core/testing/fake-api-clients-server"),
);

const PATH = "/app/workspace/core/collaboration/grants/from-me/g";
const PARAMS = { id: "g" };

describe("a grant one gave", () => {
  it("loads the grant, what it is for and who has it", async () => {
    apiClient.application.loadAccessGrant.mockResolvedValue({
      access_grant: { ref_id: "g" },
      entity: { ref_id: "7" },
      grantee: { ref_id: "bob" },
      can_revoke: true,
    } as never);

    expect(await loader(loaderArgs(PATH, PARAMS))).toEqual({
      accessGrant: { ref_id: "g" },
      entity: { ref_id: "7" },
      grantee: { ref_id: "bob" },
    });
  });

  it("is not found for a grant one cannot take back", async () => {
    apiClient.application.loadAccessGrant.mockResolvedValue({
      access_grant: { ref_id: "g" },
      can_revoke: false,
    } as never);

    await expect(loader(loaderArgs(PATH, PARAMS))).rejects.toMatchObject({
      status: 404,
    });
  });

  it("changes what the grant allows and stays on it", async () => {
    await expectPost(action, {
      path: PATH,
      params: PARAMS,
      form: {
        intent: "update",
        accessLevel: AccessLevel.COMMENTER,
        entityType: NamedEntityTag.DOC,
        entityRefId: "7",
      },
      calls: "application.updateGrantForEntity",
      with: {
        entity_type: NamedEntityTag.DOC,
        entity_ref_id: "7",
        access_grant_ref_id: "g",
        access_level: AccessLevel.COMMENTER,
      },
      to: PATH,
    });
  });

  it("takes the grant back and goes back to the collaborations", async () => {
    await expectPost(action, {
      path: PATH,
      params: PARAMS,
      form: {
        intent: "revoke",
        entityType: NamedEntityTag.DOC,
        entityRefId: "7",
      },
      calls: "application.removeGrantForEntity",
      with: {
        entity_type: NamedEntityTag.DOC,
        entity_ref_id: "7",
        access_grant_ref_id: "g",
      },
      to: "/app/workspace/core/collaboration",
    });
  });

  it("shows what the WebAPI refused", async () => {
    apiClient.application.removeGrantForEntity.mockRejectedValue(
      makeApiError(422, validationErrorBody("body", "Not allowed")),
    );

    expect(
      await action(
        actionArgs(
          PATH,
          {
            intent: "revoke",
            entityType: NamedEntityTag.DOC,
            entityRefId: "7",
          },
          PARAMS,
        ),
      ),
    ).toMatchObject({ theType: "some-error-no-data" });
  });
});
