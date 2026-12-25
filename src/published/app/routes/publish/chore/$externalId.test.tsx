import { describe, expect, it, vi } from "vitest";
import { makeApiError } from "@jupiter/core/testing/api-error";
import { apiClient } from "@jupiter/core/testing/fake-api-client";
import { loaderArgs } from "@jupiter/core/testing/route-args";
import { aChore } from "@jupiter/core/apps/chores/testing/chore";
import { anAspect } from "@jupiter/core/apps/life_plan/testing/life-plan";
import { anInboxTask } from "@jupiter/core/common/sub/inbox_tasks/testing/inbox-task";
import { NamedEntityTag } from "@jupiter/webapi-client";

import { itIsAPublishedPage } from "~/testing/published-page";
import * as page from "~/routes/publish/chore/$externalId";

const { loader } = page;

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

describe("the published page of a chore, shown", () => {
  itIsAPublishedPage(page, {
    path: "/publish/ext",
    pattern: "/publish/:externalId",
    entityType: NamedEntityTag.CHORE,
    loaderData: {
      chore: aChore("1", "Water the plants"),
      tags: [],
      contacts: [],
      location: null,
      note: null,
      aspect: anAspect("2", "Home", null, []),
      chapter: null,
      goal: null,
      inboxTasks: [anInboxTask("40", { name: "Water on Monday" as never })],
      inboxTasksTotalCnt: 1,
      inboxTasksPageSize: 20,
    },
    shows: "Water on Monday",
    notFound: "Could not find published chore ext!",
    error: "There was an error loading published chore ext! Please try again!",
  });
});
