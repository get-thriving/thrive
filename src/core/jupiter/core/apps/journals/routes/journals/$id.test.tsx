// @vitest-environment node
import { describe, expect, it, vi } from "vitest";
import { RecurringTaskPeriod, WorkspaceFeature } from "@jupiter/webapi-client";

import { makeApiError } from "#/core/testing/api-error";
import { apiClient } from "#/core/testing/fake-api-client";
import { loaderArgs } from "#/core/testing/route-args";
import { expectPost, publishPosts } from "#/core/testing/route-cases";
import { action, loader } from "#/core/apps/journals/routes/journals/$id";
import { aWorkspace } from "#/core/workspaces/testing/workspace";

vi.mock(
  "#/core/infra/api-clients.server",
  () => import("#/core/testing/fake-api-clients-server"),
);

const PATH = "/app/workspace/apps/journals/1";
const PARAMS = { id: "1" };

function withJournal(closed: WorkspaceFeature[]) {
  apiClient.application.getSummaries.mockResolvedValue({
    workspace: aWorkspace(closed),
    aspects: [{ ref_id: "a" }],
    goals: null,
  } as never);
  apiClient.tags.tagFind.mockResolvedValue({ tags: [] } as never);
  apiClient.journals.journalLoad.mockResolvedValue({
    journal: {
      ref_id: "1",
      right_now: "2026-06-15",
      period: RecurringTaskPeriod.WEEKLY,
    },
    journal_stats: {},
    sub_period_journals: [],
    tags: [],
  } as never);
}

describe("the journal page", () => {
  it("loads the journal and the time plan of its period", async () => {
    withJournal([]);
    apiClient.timePlans.timePlanLoadForTimeDateAndPeriod.mockResolvedValue({
      time_plan: { ref_id: "9" },
      sub_period_time_plans: [{ ref_id: "8" }],
    } as never);

    const data = await loader(loaderArgs(PATH, PARAMS));

    expect(
      apiClient.timePlans.timePlanLoadForTimeDateAndPeriod,
    ).toHaveBeenCalledWith(
      expect.objectContaining({
        right_now: "2026-06-15",
        period: RecurringTaskPeriod.WEEKLY,
      }),
    );
    expect(data).toMatchObject({
      journal: { ref_id: "1" },
      allAspects: [{ ref_id: "a" }],
      allGoals: undefined,
      timePlan: { ref_id: "9" },
      subTimePlans: [{ ref_id: "8" }],
      publishEntity: null,
      accessStatus: null,
    });
  });

  it("has no time plans when the workspace has none", async () => {
    withJournal([WorkspaceFeature.TIME_PLANS]);

    const data = await loader(loaderArgs(PATH, PARAMS));

    expect(
      apiClient.timePlans.timePlanLoadForTimeDateAndPeriod,
    ).not.toHaveBeenCalled();
    expect(data).toMatchObject({ timePlan: undefined, subTimePlans: [] });
  });

  it("is not found for a journal that is not there", async () => {
    withJournal([]);
    apiClient.journals.journalLoad.mockRejectedValue(makeApiError(404));

    await expect(loader(loaderArgs(PATH, PARAMS))).rejects.toMatchObject({
      status: 404,
    });
  });

  it("moves the journal to another time", async () => {
    await expectPost(action, {
      path: PATH,
      params: PARAMS,
      form: {
        intent: "change-time-config",
        rightNow: "2026-06-22",
        period: RecurringTaskPeriod.DAILY,
      },
      calls: "journals.journalChangeTimeConfig",
      with: {
        ref_id: "1",
        right_now: { should_change: true, value: "2026-06-22" },
        period: { should_change: true, value: RecurringTaskPeriod.DAILY },
      },
      to: PATH,
    });
  });

  it.each([
    ["refresh-stats", "journalRefreshStats", PATH],
    ["archive", "journalArchive", "/app/workspace/apps/journals"],
    ["remove", "journalRemove", "/app/workspace/apps/journals"],
  ])("does %s", async (intent, method, to) => {
    await expectPost(action, {
      path: PATH,
      params: PARAMS,
      form: { intent },
      calls: `journals.${method}`,
      with: { ref_id: "1" },
      to,
    });
  });

  it.each(publishPosts(PATH, PARAMS))("does %s", async (_, post) => {
    await expectPost(action, post);
  });
});
