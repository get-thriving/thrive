// @vitest-environment node
import { describe, expect, it, vi } from "vitest";
import { makeApiError } from "@jupiter/core/testing/api-error";
import { apiClient } from "@jupiter/core/testing/fake-api-client";
import { loaderArgs } from "@jupiter/core/testing/route-args";

import { loader } from "~/routes/publish/chore/$externalId";

vi.mock(
  "@jupiter/core/infra/api-clients.server",
  () => import("@jupiter/core/testing/fake-api-clients-server"),
);

const URL_PATH = "/publish/ext";
const PARAMS = { externalId: "ext" };

describe("the published page of a chore", () => {
  it("loads what was shared", async () => {
    apiClient.chores.choreLoadPublic.mockResolvedValue({
      aspect: { k: "aspect" },
      chapter: { k: "chapter" },
      chore: {
        k: "chore",
        name: "Shared",
        last_modified_time: "2026-06-15T09:00:00Z",
      },
      contacts: { k: "contacts" },
      goal: { k: "goal" },
      inbox_tasks: { k: "inbox_tasks" },
      inbox_tasks_page_size: { k: "inbox_tasks_page_size" },
      inbox_tasks_total_cnt: { k: "inbox_tasks_total_cnt" },
      location: { k: "location" },
      note: { k: "note" },
      tags: { k: "tags" },
    } as never);

    const result = await loader(loaderArgs(URL_PATH, PARAMS));

    expect(apiClient.chores.choreLoadPublic).toHaveBeenCalledWith({
      external_id: "ext",
      inbox_task_retrieve_offset: undefined,
    });
    expect(result).toMatchObject({
      aspect: { k: "aspect" },
      chapter: { k: "chapter" },
      chore: {
        k: "chore",
        name: "Shared",
        last_modified_time: "2026-06-15T09:00:00Z",
      },
      contacts: { k: "contacts" },
      goal: { k: "goal" },
      inboxTasks: { k: "inbox_tasks" },
      inboxTasksPageSize: { k: "inbox_tasks_page_size" },
      inboxTasksTotalCnt: { k: "inbox_tasks_total_cnt" },
      location: { k: "location" },
      note: { k: "note" },
      tags: { k: "tags" },
    });
    expect(result?.pageMeta).toMatchObject({
      name: "Shared",
      canonicalUrl: expect.stringContaining(URL_PATH),
    });
  });

  it("fills in what the owner did not share", async () => {
    apiClient.chores.choreLoadPublic.mockResolvedValue({
      aspect: { k: "aspect" },
      chore: {
        k: "chore",
        name: "Shared",
        last_modified_time: "2026-06-15T09:00:00Z",
      },
      inbox_tasks: { k: "inbox_tasks" },
      inbox_tasks_page_size: { k: "inbox_tasks_page_size" },
      inbox_tasks_total_cnt: { k: "inbox_tasks_total_cnt" },
    } as never);

    expect(await loader(loaderArgs(URL_PATH, PARAMS))).toMatchObject({
      chapter: null,
      contacts: [],
      goal: null,
      location: null,
      note: null,
      tags: [],
    });
  });

  it("is not found when nothing is shared there", async () => {
    apiClient.chores.choreLoadPublic.mockRejectedValue(makeApiError(404));

    await expect(loader(loaderArgs(URL_PATH, PARAMS))).rejects.toMatchObject({
      status: 404,
    });
  });
});
