// @vitest-environment node
import { describe, expect, it, vi } from "vitest";

import { makeApiError } from "#/core/testing/api-error";
import { apiClient } from "#/core/testing/fake-api-client";
import { loaderArgs } from "#/core/testing/route-args";
import { loader } from "#/core/apps/time_plans/routes/time-plans/$id/$activityId";

vi.mock(
  "#/core/infra/api-clients.server",
  () => import("#/core/testing/fake-api-clients-server"),
);

const PATH = "/app/workspace/apps/time-plans/tp/a";
const PARAMS = { id: "tp", activityId: "a" };

describe("the time plan activity panel", () => {
  it("loads the activity, its target and its time events", async () => {
    apiClient.timePlans.timePlanActivityLoadForPanel.mockResolvedValue({
      time_plan_activity: { ref_id: "a" },
      target_habit: { ref_id: "h" },
      target_habit_info: { streak: [] },
      time_event_blocks: [{ ref_id: "e" }],
      stack_inbox_tasks: [{ ref_id: "i" }],
    } as never);

    expect(await loader(loaderArgs(PATH, PARAMS))).toMatchObject({
      timePlanActivity: { ref_id: "a" },
      targetHabit: { ref_id: "h" },
      targetHabitInfo: { streak: [] },
      stackInboxTasks: [],
      choreStackInboxTasks: [],
      activityTimeEventBlocks: [{ ref_id: "e" }],
    });
    expect(
      apiClient.timePlans.timePlanActivityLoadForPanel,
    ).toHaveBeenCalledWith({
      ref_id: "a",
      allow_archived: true,
    });
  });

  it.each([
    ["target_habit_stack", "stackInboxTasks", "choreStackInboxTasks"],
    ["target_chore_stack", "choreStackInboxTasks", "stackInboxTasks"],
  ])(
    "gives the tasks of a stack to the panel of its %s",
    async (target, has, hasNot) => {
      apiClient.timePlans.timePlanActivityLoadForPanel.mockResolvedValue({
        time_plan_activity: { ref_id: "a" },
        [target]: { ref_id: "s" },
        stack_inbox_tasks: [{ ref_id: "i" }],
        time_event_blocks: [],
      } as never);

      expect(await loader(loaderArgs(PATH, PARAMS))).toMatchObject({
        [has]: [{ ref_id: "i" }],
        [hasNot]: [],
      });
    },
  );

  it("is not found for an activity that is not there", async () => {
    apiClient.timePlans.timePlanActivityLoadForPanel.mockRejectedValue(
      makeApiError(404),
    );

    await expect(loader(loaderArgs(PATH, PARAMS))).rejects.toMatchObject({
      status: 404,
    });
  });
});
