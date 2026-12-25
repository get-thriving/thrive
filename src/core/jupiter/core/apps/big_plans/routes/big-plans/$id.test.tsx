// @vitest-environment node
import { describe, expect, it, vi } from "vitest";
import {
  WorkspaceFeature,
  BigPlanStatus,
  Difficulty,
  Eisen,
  SyncTarget,
} from "@jupiter/webapi-client";

import { makeApiError } from "#/core/testing/api-error";
import { apiClient } from "#/core/testing/fake-api-client";
import { loaderArgs } from "#/core/testing/route-args";
import {
  expectPost,
  noTagsOrContacts,
  publishPosts,
  withSummaries,
} from "#/core/testing/route-cases";
import { action, loader } from "#/core/apps/big_plans/routes/big-plans/$id";
import { aScoreOverview } from "#/core/gamification/testing/score";

vi.mock(
  "#/core/infra/api-clients.server",
  () => import("#/core/testing/fake-api-clients-server"),
);

const PATH = "/app/workspace/apps/big-plans/3";
const PARAMS = { id: "3" };
const BIG_PLANS = "/app/workspace/apps/big-plans";

const FIELDS = {
  name: "Move house",
  status: BigPlanStatus.NOT_STARTED,
  eisen: Eisen.IMPORTANT,
  difficulty: Difficulty.HARD,
  dependencyRefIds: "",
};

function withBigPlan(closed: WorkspaceFeature[]) {
  withSummaries(closed, { big_plans: [] });
  noTagsOrContacts();
  apiClient.bigPlans.bigPlanLoad.mockResolvedValue({
    big_plan: { ref_id: "3" },
    contacts: [],
    stats: {},
    milestones: [],
    inbox_tasks: [],
    time_event_blocks: [],
  } as never);
}

describe("the big plan page's loader", () => {
  it("loads the big plan and the time plan activities that plan it", async () => {
    withBigPlan([]);
    apiClient.timePlans.timePlanActivityFindForTarget.mockResolvedValue({
      entries: [{ ref_id: "7" }],
    } as never);

    expect(await loader(loaderArgs(PATH, PARAMS))).toMatchObject({
      bigPlan: { ref_id: "3" },
      milestones: [],
      contacts: [],
      location: null,
      timePlanEntries: [{ ref_id: "7" }],
      publishEntity: null,
    });
    expect(
      apiClient.timePlans.timePlanActivityFindForTarget,
    ).toHaveBeenCalledWith(
      expect.objectContaining({ target: "BigPlan:std:3" }),
    );
  });

  it("asks for no time plans when the workspace has none", async () => {
    withBigPlan([WorkspaceFeature.TIME_PLANS]);

    expect(
      (await loader(loaderArgs(PATH, PARAMS)))?.timePlanEntries,
    ).toBeUndefined();
  });

  it("is not found for a big plan that is not there", async () => {
    withBigPlan([WorkspaceFeature.TIME_PLANS]);
    apiClient.bigPlans.bigPlanLoad.mockRejectedValue(makeApiError(404));

    await expect(loader(loaderArgs(PATH, PARAMS))).rejects.toMatchObject({
      status: 404,
    });
  });
});

describe("the big plan page's action", () => {
  it.each([
    ["mark-done", BigPlanStatus.DONE],
    ["mark-not-done", BigPlanStatus.NOT_DONE],
    ["start", BigPlanStatus.IN_PROGRESS],
    ["restart", BigPlanStatus.IN_PROGRESS],
    ["block", BigPlanStatus.BLOCKED],
    ["stop", BigPlanStatus.NOT_STARTED],
    ["reactivate", BigPlanStatus.NOT_STARTED],
    ["update", BigPlanStatus.NOT_STARTED],
  ])("%s sets the status to %s", async (intent, status) => {
    await expectPost(action, {
      path: PATH,
      params: PARAMS,
      form: { intent, ...FIELDS },
      calls: "bigPlans.bigPlanUpdate",
      with: expect.objectContaining({
        ref_id: "3",
        status: { should_change: true, value: status },
        aspect_ref_id: { should_change: false },
        actionable_date: { should_change: true, value: undefined },
        dependency_ref_ids: { should_change: true, value: [] },
      }),
      to: BIG_PLANS,
    });
  });

  it("files it under its aspect and after the plans it depends on", async () => {
    await expectPost(action, {
      path: PATH,
      params: PARAMS,
      form: {
        intent: "update",
        ...FIELDS,
        aspect: "2",
        chapter: "c1",
        goal: "",
        dueDate: "2026-09-01",
        dependencyRefIds: "1,2",
      },
      calls: "bigPlans.bigPlanUpdate",
      with: expect.objectContaining({
        aspect_ref_id: { should_change: true, value: "2" },
        chapter_ref_id: { should_change: true, value: "c1" },
        goal_ref_id: { should_change: true, value: undefined },
        due_date: { should_change: true, value: "2026-09-01" },
        dependency_ref_ids: { should_change: true, value: ["1", "2"] },
      }),
      to: BIG_PLANS,
    });
  });

  it("goes back to the list with the score earned, as without one", async () => {
    const result = await expectPost(action, {
      path: PATH,
      params: PARAMS,
      form: { intent: "mark-done", ...FIELDS },
      calls: "bigPlans.bigPlanUpdate",
      with: expect.anything(),
      returns: {
        record_score_result: {
          latest_task_score: 5,
          has_lucky_puppy_bonus: false,
          score_overview: aScoreOverview(),
        },
      },
      to: BIG_PLANS,
    });

    expect((result as Response).headers.get("Set-Cookie")).toBeTruthy();
  });

  it("adds a note", async () => {
    await expectPost(action, {
      path: PATH,
      params: PARAMS,
      form: { intent: "create-note" },
      calls: "notes.noteCreate",
      with: { owner: "BigPlan:std:3", content: [] },
      to: PATH,
    });
  });

  it.each([
    ["archive", "bigPlanArchive"],
    ["remove", "bigPlanRemove"],
  ])("does %s", async (intent, method) => {
    await expectPost(action, {
      path: PATH,
      params: PARAMS,
      form: { intent },
      calls: `bigPlans.${method}`,
      with: { ref_id: "3" },
      to: BIG_PLANS,
    });
  });

  it("works out the big plan's stats again", async () => {
    await expectPost(action, {
      path: PATH,
      params: PARAMS,
      form: { intent: "refresh-stats" },
      calls: "stats.statsDo",
      with: {
        stats_targets: [SyncTarget.BIG_PLANS],
        filter_big_plan_ref_ids: ["3"],
        filter_habit_ref_ids: undefined,
        filter_journal_ref_ids: undefined,
      },
      to: PATH,
    });
  });

  it.each(publishPosts(PATH, PARAMS))("does %s", async (_, post) => {
    await expectPost(action, post);
  });
});
