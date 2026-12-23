// @vitest-environment node
import { describe, expect, it, vi } from "vitest";
import { RecurringTaskPeriod } from "@jupiter/webapi-client";

import { apiClient } from "#/core/testing/fake-api-client";
import { loaderArgs } from "#/core/testing/route-args";
import { loader } from "#/core/apps/journals/routes/journals";
import { openDefaultBranch } from "#/core/infra/open-default-branch.server";

vi.mock(
  "#/core/infra/api-clients.server",
  () => import("#/core/testing/fake-api-clients-server"),
);

vi.mock("#/core/infra/open-default-branch.server", () => ({
  openDefaultBranch: vi.fn(),
}));

const PATH = "/app/workspace/apps/journals";

function aJournal(refId: string, ownerRefId: string, rightNow: string) {
  return {
    journal: {
      ref_id: refId,
      period: RecurringTaskPeriod.DAILY,
      right_now: rightNow,
    },
    owner: { ref_id: ownerRefId },
  };
}

describe("the journals page", () => {
  it("loads the journals, the settings and the tags", async () => {
    const entries = [aJournal("1", "ada", "2026-06-14")];
    apiClient.journals.journalFind.mockResolvedValue({ entries } as never);
    apiClient.journals.journalLoadSettings.mockResolvedValue({
      periods: [],
    } as never);
    apiClient.tags.tagFind.mockResolvedValue({ tags: [] } as never);

    expect(await loader(loaderArgs(PATH))).toEqual({
      entries,
      journalSettings: { periods: [] },
      allTags: [],
    });
  });

  it("opens the user's latest journal", async () => {
    apiClient.journals.journalFind.mockResolvedValue({
      entries: [
        aJournal("1", "ada", "2026-06-13"),
        aJournal("2", "ada", "2026-06-14"),
        aJournal("3", "bob", "2026-06-15"),
      ],
    } as never);
    apiClient.journals.journalLoadSettings.mockResolvedValue({} as never);
    apiClient.tags.tagFind.mockResolvedValue({ tags: [] } as never);

    await loader(loaderArgs(PATH));
    const pick = vi.mocked(openDefaultBranch).mock.calls[0][3];

    expect(pick("2026-06-15" as never, "ada")).toBe(`${PATH}/2`);
  });

  it("opens nothing when there are no journals", async () => {
    apiClient.journals.journalFind.mockResolvedValue({ entries: [] } as never);
    apiClient.journals.journalLoadSettings.mockResolvedValue({} as never);
    apiClient.tags.tagFind.mockResolvedValue({ tags: [] } as never);

    await loader(loaderArgs(PATH));
    const pick = vi.mocked(openDefaultBranch).mock.calls[0][3];

    expect(pick("2026-06-15" as never, "ada")).toBeUndefined();
  });
});
