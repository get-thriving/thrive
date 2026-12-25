import { describe, expect, it, vi } from "vitest";

import { apiClient } from "#/core/testing/fake-api-client";
import { loaderArgs } from "#/core/testing/route-args";
import { withSummaries } from "#/core/testing/route-cases";
import { aLifePlan, anAspect } from "#/core/apps/life_plan/testing/life-plan";
import { describeCreateInPlanPage } from "#/core/apps/time_plans/testing/create-in-plan-page";
import { aTimePlan } from "#/core/apps/time_plans/testing/time-plan";
import * as page from "#/core/apps/time_plans/routes/time-plans/$id/new-habit";

vi.mock(
  "#/core/infra/api-clients.server",
  () => import("#/core/testing/fake-api-clients-server"),
);

describe("the page that makes a habit from a time plan", () => {
  it("loads the time plan and the life plan to put it under", async () => {
    withSummaries([], {
      root_aspect: { ref_id: "1" },
      aspects: [{ ref_id: "1" }],
      chapters: [{ ref_id: "c" }],
      goals: [{ ref_id: "g" }],
      milestones: [{ ref_id: "m" }],
      big_plans: [{ ref_id: "b" }],
    });
    apiClient.timePlans.timePlanLoad.mockResolvedValue({
      time_plan: { ref_id: "tp" },
    } as never);
    apiClient.habits.habitStackFind.mockResolvedValue({
      entries: [{ habit_stack: { ref_id: "s" } }],
    } as never);

    expect(
      await page.loader(
        loaderArgs("/app/workspace/apps/time-plans/tp/new-habit", { id: "tp" }),
      ),
    ).toEqual({
      rootAspect: { ref_id: "1" },
      lifePlan: null,
      allAspects: [{ ref_id: "1" }],
      allChapters: [{ ref_id: "c" }],
      allGoals: [{ ref_id: "g" }],
      allMilestones: [{ ref_id: "m" }],
      timePlan: { ref_id: "tp" },
      allStacks: [{ ref_id: "s" }],
    });
    expect(apiClient.timePlans.timePlanLoad).toHaveBeenCalledWith(
      expect.objectContaining({ ref_id: "tp" }),
    );
  });
});

const ROOT = anAspect("1", "Life", null);

describeCreateInPlanPage({
  page,
  path: "new-habit",
  label: "New habit",
  loaderData: {
    rootAspect: ROOT,
    lifePlan: aLifePlan(),
    allAspects: [ROOT],
    allChapters: [],
    allGoals: [],
    allMilestones: [],
    timePlan: aTimePlan("tp"),
    allStacks: [],
  },
  error: "There was an error creating the habit! Please try again!",
});
