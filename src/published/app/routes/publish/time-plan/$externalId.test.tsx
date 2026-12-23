// @vitest-environment node
import { describe, expect, it, vi } from "vitest";
import { makeApiError } from "@jupiter/core/testing/api-error";
import { apiClient } from "@jupiter/core/testing/fake-api-client";
import { loaderArgs } from "@jupiter/core/testing/route-args";

import { loader } from "~/routes/publish/time-plan/$externalId";

vi.mock(
  "@jupiter/core/infra/api-clients.server",
  () => import("@jupiter/core/testing/fake-api-clients-server"),
);

const URL_PATH = "/publish/ext";
const PARAMS = { externalId: "ext" };

describe("the published page of a time plan", () => {
  it("loads what was shared", async () => {
    apiClient.timePlans.timePlanLoadPublic.mockResolvedValue({
      activities: { k: "activities" },
      activity_doneness: { k: "activity_doneness" },
      aspects: { k: "aspects" },
      big_plan_stats: { k: "big_plan_stats" },
      chapters: { k: "chapters" },
      goals: { k: "goals" },
      note: { k: "note" },
      tags: { k: "tags" },
      target_big_plans: { k: "target_big_plans" },
      target_chore_stacks: { k: "target_chore_stacks" },
      target_chores: { k: "target_chores" },
      target_habit_stacks: { k: "target_habit_stacks" },
      target_habits: { k: "target_habits" },
      target_inbox_tasks: { k: "target_inbox_tasks" },
      target_todo_tasks: { k: "target_todo_tasks" },
      time_plan: {
        k: "time_plan",
        name: "Shared",
        last_modified_time: "2026-06-15T09:00:00Z",
      },
    } as never);

    const result = await loader(loaderArgs(URL_PATH, PARAMS));

    expect(apiClient.timePlans.timePlanLoadPublic).toHaveBeenCalledWith({
      external_id: "ext",
    });
    expect(result).toMatchObject({
      activities: { k: "activities" },
      activityDoneness: { k: "activity_doneness" },
      aspects: { k: "aspects" },
      bigPlanStats: { k: "big_plan_stats" },
      chapters: { k: "chapters" },
      goals: { k: "goals" },
      note: { k: "note" },
      tags: { k: "tags" },
      targetBigPlans: { k: "target_big_plans" },
      targetChoreStacks: { k: "target_chore_stacks" },
      targetChores: { k: "target_chores" },
      targetHabitStacks: { k: "target_habit_stacks" },
      targetHabits: { k: "target_habits" },
      targetInboxTasks: { k: "target_inbox_tasks" },
      targetTodoTasks: { k: "target_todo_tasks" },
      timePlan: {
        k: "time_plan",
        name: "Shared",
        last_modified_time: "2026-06-15T09:00:00Z",
      },
    });
    expect(result?.pageMeta).toMatchObject({
      name: "Shared",
      canonicalUrl: expect.stringContaining(URL_PATH),
    });
  });

  it("fills in what the owner did not share", async () => {
    apiClient.timePlans.timePlanLoadPublic.mockResolvedValue({
      activities: { k: "activities" },
      aspects: { k: "aspects" },
      chapters: { k: "chapters" },
      goals: { k: "goals" },
      note: { k: "note" },
      time_plan: {
        k: "time_plan",
        name: "Shared",
        last_modified_time: "2026-06-15T09:00:00Z",
      },
    } as never);

    expect(await loader(loaderArgs(URL_PATH, PARAMS))).toMatchObject({
      activityDoneness: {},
      bigPlanStats: [],
      tags: [],
      targetBigPlans: [],
      targetChoreStacks: [],
      targetChores: [],
      targetHabitStacks: [],
      targetHabits: [],
      targetInboxTasks: [],
      targetTodoTasks: [],
    });
  });

  it("is not found when nothing is shared there", async () => {
    apiClient.timePlans.timePlanLoadPublic.mockRejectedValue(makeApiError(404));

    await expect(loader(loaderArgs(URL_PATH, PARAMS))).rejects.toMatchObject({
      status: 404,
    });
  });
});
