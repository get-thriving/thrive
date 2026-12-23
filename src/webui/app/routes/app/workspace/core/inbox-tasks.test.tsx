// @vitest-environment node
import { describe, expect, it, vi } from "vitest";
import { apiClient } from "@jupiter/core/testing/fake-api-client";
import { loaderArgs } from "@jupiter/core/testing/route-args";

import { loader } from "~/routes/app/workspace/core/inbox-tasks";

vi.mock(
  "@jupiter/core/infra/api-clients.server",
  () => import("@jupiter/core/testing/fake-api-clients-server"),
);

describe("the inbox", () => {
  it("loads the inbox tasks that are not archived", async () => {
    apiClient.inboxTasks.inboxTaskFind.mockResolvedValue({
      entries: [{ inbox_task: { ref_id: "t" } }],
    } as never);

    expect(await loader(loaderArgs("/app/workspace/core/inbox-tasks"))).toEqual(
      {
        entries: [{ inbox_task: { ref_id: "t" } }],
      },
    );
    expect(apiClient.inboxTasks.inboxTaskFind).toHaveBeenCalledWith(
      expect.objectContaining({ allow_archived: false }),
    );
  });
});
