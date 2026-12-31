import { describe, expect, it, vi } from "vitest";
import { makeApiError } from "@jupiter/core/testing/api-error";
import { apiClient } from "@jupiter/core/testing/fake-api-client";
import { loaderArgs } from "@jupiter/core/testing/route-args";
import { aNote } from "@jupiter/core/common/sub/notes/testing/note";
import {
  ACTIVITIES,
  ASPECTS,
  BIG_PLAN_STATS,
  DONENESS,
  GOALS,
  PLAN,
  TARGETS,
} from "@jupiter/core/apps/time_plans/testing/plan-world";
import { renderRoute } from "@jupiter/core/testing/render";
import { itExplainsLoadErrors } from "@jupiter/core/testing/route-page";
import { screen } from "@testing-library/react";

import * as page from "~/routes/publish/time-plan/$externalId";

const { loader } = page;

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

describe("the published page of a time plan, shown", () => {
  const PATTERN = "/publish/:externalId";

  function show(activities = ACTIVITIES) {
    return renderRoute(page, {
      path: URL_PATH,
      pattern: PATTERN,
      loaderData: {
        timePlan: PLAN,
        tags: [],
        note: aNote(),
        activities,
        aspects: ASPECTS,
        chapters: [],
        goals: GOALS,
        targetInboxTasks: TARGETS.inboxTasks,
        targetBigPlans: TARGETS.bigPlans,
        bigPlanStats: [...BIG_PLAN_STATS.values()],
        targetTodoTasks: TARGETS.todoTasks,
        targetHabits: TARGETS.habits,
        targetHabitStacks: [],
        targetChoreStacks: [],
        targetChores: [],
        activityDoneness: DONENESS,
      },
    });
  }

  it("shows the plan and its activities, for reading only", async () => {
    show();

    expect(await screen.findByText("Activities")).toBeTruthy();
    expect(screen.getAllByText("Write the report").length).toBeGreaterThan(0);
    expect(screen.getAllByText("Move house").length).toBeGreaterThan(0);
  });

  it("leaves out the activities when there are none", async () => {
    show([]);

    expect(await screen.findByText("Notes")).toBeTruthy();
    expect(screen.queryByText("Activities")).toBeNull();
  });

  itExplainsLoadErrors(page, {
    path: URL_PATH,
    pattern: PATTERN,
    notFound: "Could not find published time plan ext!",
    error:
      "There was an error loading published time plan ext! Please try again!",
  });
});
