// @vitest-environment node
import { describe, expect, it, vi } from "vitest";

import { apiClient } from "#/core/testing/fake-api-client";
import { loaderArgs } from "#/core/testing/route-args";
import { loader } from "#/core/apps/chores/routes/chores/stacks";

vi.mock(
  "#/core/infra/api-clients.server",
  () => import("#/core/testing/fake-api-clients-server"),
);

describe("the chore stacks page", () => {
  it("loads the stacks", async () => {
    apiClient.chores.choreStackFind.mockResolvedValue({
      entries: [{ chore_stack: { ref_id: "s1" } }],
    } as never);

    expect(
      await loader(loaderArgs("/app/workspace/apps/chores/stacks")),
    ).toEqual({ entries: [{ chore_stack: { ref_id: "s1" } }] });
  });
});
