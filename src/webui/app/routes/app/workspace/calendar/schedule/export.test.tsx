// @vitest-environment node
import { describe, expect, it, vi } from "vitest";
import { apiClient } from "@jupiter/core/testing/fake-api-client";
import { loaderArgs } from "@jupiter/core/testing/route-args";

import { loader } from "~/routes/app/workspace/calendar/schedule/export";

vi.mock(
  "@jupiter/core/infra/api-clients.server",
  () => import("@jupiter/core/testing/fake-api-clients-server"),
);

describe("the schedule exports list", () => {
  it("loads the exports that are not archived", async () => {
    apiClient.schedule.scheduleExportFind.mockResolvedValue({
      entries: [{ schedule_export: { ref_id: "x" } }],
    } as never);

    expect(
      await loader(loaderArgs("/app/workspace/calendar/schedule/export")),
    ).toEqual({
      entries: [{ schedule_export: { ref_id: "x" } }],
    });
    expect(apiClient.schedule.scheduleExportFind).toHaveBeenCalledWith({
      include_notes: false,
      include_tags: false,
      allow_archived: false,
    });
  });
});
