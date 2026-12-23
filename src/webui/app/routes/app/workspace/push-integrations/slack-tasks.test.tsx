// @vitest-environment node
import { describe, expect, it, vi } from "vitest";
import { apiClient } from "@jupiter/core/testing/fake-api-client";
import { loaderArgs } from "@jupiter/core/testing/route-args";

import { loader } from "~/routes/app/workspace/push-integrations/slack-tasks";

vi.mock(
  "@jupiter/core/infra/api-clients.server",
  () => import("@jupiter/core/testing/fake-api-clients-server"),
);

describe("the slack tasks", () => {
  it("lists those not archived", async () => {
    apiClient.pushIntegrations.slackTaskFind.mockResolvedValue({
      entries: [{ ref_id: "t" }],
    } as never);

    expect(
      await loader(loaderArgs("/app/workspace/push-integrations/slack-tasks")),
    ).toEqual([{ ref_id: "t" }]);
    expect(apiClient.pushIntegrations.slackTaskFind).toHaveBeenCalledWith({
      allow_archived: false,
      include_inbox_tasks: false,
    });
  });
});
