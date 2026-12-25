// @vitest-environment node
import { describe, expect, it, vi } from "vitest";
import { makeApiError } from "@jupiter/core/testing/api-error";
import { apiClient } from "@jupiter/core/testing/fake-api-client";
import { loaderArgs } from "@jupiter/core/testing/route-args";
import { NamedEntityTag } from "@jupiter/webapi-client";

import GetAccessForEntityRoute, {
  loader,
} from "~/routes/app/workspace/core/access/get-access-for-entity";

vi.mock(
  "@jupiter/core/infra/api-clients.server",
  () => import("@jupiter/core/testing/fake-api-clients-server"),
);

const PATH = `/app/workspace/core/access/get-access-for-entity?entityType=${NamedEntityTag.DOC}&entityRefId=7`;

describe("who has access to an entity", () => {
  it("loads the grants and the people they are for", async () => {
    apiClient.application.getAccessForEntity.mockResolvedValue({
      entries: [{ ref_id: "g" }],
      users: [{ ref_id: "bob" }],
    } as never);

    expect(await loader(loaderArgs(PATH))).toEqual({
      entries: [{ ref_id: "g" }],
      users: [{ ref_id: "bob" }],
    });
    expect(apiClient.application.getAccessForEntity).toHaveBeenCalledWith({
      entity_type: NamedEntityTag.DOC,
      entity_ref_id: "7",
    });
  });

  it("is not found for an entity that is not there", async () => {
    apiClient.application.getAccessForEntity.mockRejectedValue(
      makeApiError(404),
    );

    await expect(loader(loaderArgs(PATH))).rejects.toMatchObject({
      status: 404,
    });
  });

  it("shows nothing itself", () => {
    expect(GetAccessForEntityRoute()).toBeNull();
  });
});
