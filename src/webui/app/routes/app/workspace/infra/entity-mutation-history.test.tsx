// @vitest-environment node
import { describe, expect, it, vi } from "vitest";
import { apiClient } from "@jupiter/core/testing/fake-api-client";
import { loaderArgs } from "@jupiter/core/testing/route-args";
import { NamedEntityTag } from "@jupiter/webapi-client";

import { loader } from "~/routes/app/workspace/infra/entity-mutation-history";

vi.mock(
  "@jupiter/core/infra/api-clients.server",
  () => import("@jupiter/core/testing/fake-api-clients-server"),
);

describe("an entity's history of changes", () => {
  it("loads the changes made to it and who made them", async () => {
    apiClient.infra.getEntityMutationHistory.mockResolvedValue({
      entries: [{ mutation_id: "m" }],
      users: [{ ref_id: "ada" }],
    } as never);

    expect(
      await loader(
        loaderArgs(
          `/app/workspace/infra/entity-mutation-history?entityType=${NamedEntityTag.CHORE}&entityRefId=c`,
        ),
      ),
    ).toEqual({ entries: [{ mutation_id: "m" }], users: [{ ref_id: "ada" }] });
    expect(apiClient.infra.getEntityMutationHistory).toHaveBeenCalledWith({
      entity_type: NamedEntityTag.CHORE,
      entity_ref_id: "c",
    });
  });
});
