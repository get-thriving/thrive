// @vitest-environment node
import { describe, expect, it, vi } from "vitest";
import { apiClient } from "@jupiter/core/testing/fake-api-client";
import { loaderArgs } from "@jupiter/core/testing/route-args";
import { NamedEntityTag } from "@jupiter/webapi-client";

import { loader } from "~/routes/app/workspace/core/publish";

vi.mock(
  "@jupiter/core/infra/api-clients.server",
  () => import("@jupiter/core/testing/fake-api-clients-server"),
);

describe("the published entities list", () => {
  it("loads what is published and the kinds of entity that can be", async () => {
    apiClient.publish.publishEntityFind.mockResolvedValue({
      publish_entities: [{ ref_id: "p" }],
    } as never);
    apiClient.publish.publishEntityLoadSettings.mockResolvedValue({
      allowed_publish_owner_entity_types: [NamedEntityTag.DOC],
    } as never);

    expect(await loader(loaderArgs("/app/workspace/core/publish"))).toEqual({
      publishEntities: [{ ref_id: "p" }],
      publishOwnerFilterTags: [NamedEntityTag.DOC],
    });
    expect(apiClient.publish.publishEntityFind).toHaveBeenCalledWith(
      expect.objectContaining({ allow_archived: false }),
    );
  });
});
