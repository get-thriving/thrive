// @vitest-environment node
import { describe, expect, it, vi } from "vitest";
import { makeApiError } from "@jupiter/core/testing/api-error";
import { apiClient } from "@jupiter/core/testing/fake-api-client";
import { loaderArgs } from "@jupiter/core/testing/route-args";

import { loader } from "~/routes/publish/big-plan/$externalId";

vi.mock(
  "@jupiter/core/infra/api-clients.server",
  () => import("@jupiter/core/testing/fake-api-clients-server"),
);

const URL_PATH = "/publish/ext";
const PARAMS = { externalId: "ext" };

describe("the published page of a big plan", () => {
  it("loads what was shared", async () => {
    apiClient.bigPlans.bigPlanLoadPublic.mockResolvedValue({
      access_status: { k: "access_status" },
      aspect: { k: "aspect" },
      big_plan: {
        k: "big_plan",
        name: "Shared",
        last_modified_time: "2026-06-15T09:00:00Z",
      },
      chapter: { k: "chapter" },
      contacts: { k: "contacts" },
      goal: { k: "goal" },
      inbox_tasks: { k: "inbox_tasks" },
      inbox_tasks_page_size: { k: "inbox_tasks_page_size" },
      inbox_tasks_total_cnt: { k: "inbox_tasks_total_cnt" },
      location: { k: "location" },
      milestones: { k: "milestones" },
      note: { k: "note" },
      owner: { k: "owner" },
      stats: { k: "stats" },
      tags: { k: "tags" },
    } as never);

    const result = await loader(loaderArgs(URL_PATH, PARAMS));

    expect(apiClient.bigPlans.bigPlanLoadPublic).toHaveBeenCalledWith({
      external_id: "ext",
      inbox_task_retrieve_offset: undefined,
    });
    expect(result).toMatchObject({
      accessStatus: { k: "access_status" },
      aspect: { k: "aspect" },
      bigPlan: {
        k: "big_plan",
        name: "Shared",
        last_modified_time: "2026-06-15T09:00:00Z",
      },
      chapter: { k: "chapter" },
      contacts: { k: "contacts" },
      goal: { k: "goal" },
      inboxTasks: { k: "inbox_tasks" },
      inboxTasksPageSize: { k: "inbox_tasks_page_size" },
      inboxTasksTotalCnt: { k: "inbox_tasks_total_cnt" },
      location: { k: "location" },
      milestones: { k: "milestones" },
      note: { k: "note" },
      owner: { k: "owner" },
      stats: { k: "stats" },
      tags: { k: "tags" },
    });
    expect(result?.pageMeta).toMatchObject({
      name: "Shared",
      canonicalUrl: expect.stringContaining(URL_PATH),
    });
  });

  it("fills in what the owner did not share", async () => {
    apiClient.bigPlans.bigPlanLoadPublic.mockResolvedValue({
      aspect: { k: "aspect" },
      big_plan: {
        k: "big_plan",
        name: "Shared",
        last_modified_time: "2026-06-15T09:00:00Z",
      },
      inbox_tasks: { k: "inbox_tasks" },
      inbox_tasks_page_size: { k: "inbox_tasks_page_size" },
      inbox_tasks_total_cnt: { k: "inbox_tasks_total_cnt" },
      owner: { k: "owner" },
      stats: { k: "stats" },
    } as never);

    expect(await loader(loaderArgs(URL_PATH, PARAMS))).toMatchObject({
      accessStatus: null,
      chapter: null,
      contacts: [],
      goal: null,
      location: null,
      milestones: [],
      note: null,
      tags: [],
    });
  });

  it("is not found when nothing is shared there", async () => {
    apiClient.bigPlans.bigPlanLoadPublic.mockRejectedValue(makeApiError(404));

    await expect(loader(loaderArgs(URL_PATH, PARAMS))).rejects.toMatchObject({
      status: 404,
    });
  });
});
