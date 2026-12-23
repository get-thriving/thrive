// @vitest-environment node
import { describe, expect, it, vi } from "vitest";

import { apiClient } from "#/core/testing/fake-api-client";
import { loaderArgs } from "#/core/testing/route-args";
import { noTagsOrContacts, withSummaries } from "#/core/testing/route-cases";
import { loader } from "#/core/apps/chores/routes/chores/chores";

vi.mock(
  "#/core/infra/api-clients.server",
  () => import("#/core/testing/fake-api-clients-server"),
);

describe("the chores page", () => {
  it("loads the chores, their tasks and the life plan", async () => {
    withSummaries([], { aspects: [{ ref_id: "a" }] });
    noTagsOrContacts();
    apiClient.chores.choreFind.mockResolvedValue({
      entries: [{ chore: { ref_id: "1" } }],
    } as never);
    apiClient.inboxTasks.inboxTaskFind.mockResolvedValue({
      entries: [{ inbox_task: { ref_id: "40" } }],
    } as never);

    expect(
      await loader(loaderArgs("/app/workspace/apps/chores/chores")),
    ).toEqual({
      chores: [{ chore: { ref_id: "1" } }],
      allAspects: [{ ref_id: "a" }],
      allGoals: [],
      allTags: [],
      allContacts: [],
      choreInboxTasks: [{ inbox_task: { ref_id: "40" } }],
    });
    expect(apiClient.inboxTasks.inboxTaskFind).toHaveBeenCalledWith(
      expect.objectContaining({ filter_namespace: ["Chore:std"] }),
    );
  });
});
