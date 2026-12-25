import { describe, expect, it, vi } from "vitest";
import { makeApiError } from "@jupiter/core/testing/api-error";
import { apiClient } from "@jupiter/core/testing/fake-api-client";
import { loaderArgs } from "@jupiter/core/testing/route-args";
import {
  aBigPlan,
  aBigPlanMilestone,
  someBigPlanStats,
} from "@jupiter/core/apps/big_plans/testing/big-plan";
import { anAspect } from "@jupiter/core/apps/life_plan/testing/life-plan";
import { anAccessStatus } from "@jupiter/core/common/sub/access/testing/access-status";
import { anInboxTask } from "@jupiter/core/common/sub/inbox_tasks/testing/inbox-task";
import { NamedEntityTag } from "@jupiter/webapi-client";

import { itIsAPublishedPage } from "~/testing/published-page";
import * as page from "~/routes/publish/big-plan/$externalId";

const { loader } = page;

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

describe("the published page of a big plan, shown", () => {
  itIsAPublishedPage(page, {
    path: "/publish/ext",
    pattern: "/publish/:externalId",
    entityType: NamedEntityTag.BIG_PLAN,
    loaderData: {
      bigPlan: aBigPlan("3", "Move house"),
      stats: someBigPlanStats("3", 4, 1),
      aspect: anAspect("2", "Home", null, []),
      chapter: null,
      goal: null,
      milestones: [aBigPlanMilestone("8", "Pack the books", "3", "2026-08-01")],
      tags: [],
      contacts: [],
      location: null,
      note: null,
      inboxTasks: [anInboxTask("40", { name: "Book the van" as never })],
      inboxTasksTotalCnt: 1,
      inboxTasksPageSize: 20,
      owner: { ref_id: "1", name: "Ada" },
      accessStatus: anAccessStatus("BigPlan:std:3"),
    },
    shows: "Pack the books",
    notFound: "Could not find published big plan ext!",
    error:
      "There was an error loading published big plan ext! Please try again!",
  });
});
