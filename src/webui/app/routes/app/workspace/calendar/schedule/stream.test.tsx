// @vitest-environment node
import { describe, expect, it, vi } from "vitest";
import { apiClient } from "@jupiter/core/testing/fake-api-client";
import { loaderArgs } from "@jupiter/core/testing/route-args";

import { loader } from "~/routes/app/workspace/calendar/schedule/stream";

vi.mock(
  "@jupiter/core/infra/api-clients.server",
  () => import("@jupiter/core/testing/fake-api-clients-server"),
);

describe("the schedule streams list", () => {
  it("loads the streams with their tags, and the tags to filter by", async () => {
    apiClient.schedule.scheduleStreamFind.mockResolvedValue({
      entries: [{ schedule_stream: { ref_id: "s" } }],
    } as never);
    apiClient.tags.tagFind.mockResolvedValue({
      tags: [{ ref_id: "t" }],
    } as never);

    expect(
      await loader(loaderArgs("/app/workspace/calendar/schedule/stream")),
    ).toEqual({
      entries: [{ schedule_stream: { ref_id: "s" } }],
      allTags: [{ ref_id: "t" }],
    });
    expect(apiClient.schedule.scheduleStreamFind).toHaveBeenCalledWith({
      allow_archived: false,
      include_notes: false,
      include_tags: true,
    });
  });
});
