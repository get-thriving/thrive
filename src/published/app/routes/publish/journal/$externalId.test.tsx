// @vitest-environment node
import { describe, expect, it, vi } from "vitest";
import { makeApiError } from "@jupiter/core/testing/api-error";
import { apiClient } from "@jupiter/core/testing/fake-api-client";
import { loaderArgs } from "@jupiter/core/testing/route-args";

import { loader } from "~/routes/publish/journal/$externalId";

vi.mock(
  "@jupiter/core/infra/api-clients.server",
  () => import("@jupiter/core/testing/fake-api-clients-server"),
);

const URL_PATH = "/publish/ext";
const PARAMS = { externalId: "ext" };

describe("the published page of a journal", () => {
  it("loads what was shared", async () => {
    apiClient.journals.journalLoadPublic.mockResolvedValue({
      journal: {
        k: "journal",
        name: "Shared",
        last_modified_time: "2026-06-15T09:00:00Z",
      },
      journal_stats: { k: "journal_stats" },
      note: { k: "note" },
      tags: { k: "tags" },
    } as never);

    const result = await loader(loaderArgs(URL_PATH, PARAMS));

    expect(apiClient.journals.journalLoadPublic).toHaveBeenCalledWith({
      external_id: "ext",
    });
    expect(result).toMatchObject({
      journal: {
        k: "journal",
        name: "Shared",
        last_modified_time: "2026-06-15T09:00:00Z",
      },
      journalStats: { k: "journal_stats" },
      note: { k: "note" },
      tags: { k: "tags" },
    });
    expect(result?.pageMeta).toMatchObject({
      name: "Shared",
      canonicalUrl: expect.stringContaining(URL_PATH),
    });
  });

  it("fills in what the owner did not share", async () => {
    apiClient.journals.journalLoadPublic.mockResolvedValue({
      journal: {
        k: "journal",
        name: "Shared",
        last_modified_time: "2026-06-15T09:00:00Z",
      },
      journal_stats: { k: "journal_stats" },
      note: { k: "note" },
    } as never);

    expect(await loader(loaderArgs(URL_PATH, PARAMS))).toMatchObject({
      tags: [],
    });
  });

  it("is not found when nothing is shared there", async () => {
    apiClient.journals.journalLoadPublic.mockRejectedValue(makeApiError(404));

    await expect(loader(loaderArgs(URL_PATH, PARAMS))).rejects.toMatchObject({
      status: 404,
    });
  });
});
