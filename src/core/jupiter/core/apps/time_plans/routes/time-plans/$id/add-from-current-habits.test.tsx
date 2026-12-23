// @vitest-environment node
import { describe, expect, it, vi } from "vitest";
import {
  RecurringTaskPeriod,
  TimePlanActivityFeasability,
  TimePlanActivityKind,
} from "@jupiter/webapi-client";

import { makeApiError, validationErrorBody } from "#/core/testing/api-error";
import { apiClient } from "#/core/testing/fake-api-client";
import { actionArgs, loaderArgs } from "#/core/testing/route-args";
import { expectPost, locationOf } from "#/core/testing/route-cases";
import {
  action,
  loader,
} from "#/core/apps/time_plans/routes/time-plans/$id/add-from-current-habits";

vi.mock(
  "#/core/infra/api-clients.server",
  () => import("#/core/testing/fake-api-clients-server"),
);

const PARAMS = { id: "tp" };
const PICK = {
  kind: TimePlanActivityKind.FINISH,
  feasability: TimePlanActivityFeasability.MUST_DO,
};

function withTimePlan(period = RecurringTaskPeriod.WEEKLY, extra = {}) {
  apiClient.timePlans.timePlanLoad.mockResolvedValue({
    time_plan: { ref_id: "tp", period },
    activities: [{ ref_id: "a" }],
    ...extra,
  } as never);
}

const PATH =
  "/app/workspace/apps/time-plans/tp/add-from-current-habits?time-plan%5Bview%5D=calendar";

function aHabit(refId: string, period: RecurringTaskPeriod, hasOld = false) {
  return {
    habit: { ref_id: refId, gen_params: { period } },
    has_uncompleted_historical_inbox_tasks: hasOld,
  };
}

describe("adding the current habits to a time plan", () => {
  it("loads the tasks of the habits that make them for longer than the plan, or have old ones", async () => {
    withTimePlan(RecurringTaskPeriod.WEEKLY);
    apiClient.habits.habitFindSuitableForTimePlan.mockResolvedValue({
      entries: [
        aHabit("monthly", RecurringTaskPeriod.MONTHLY),
        aHabit("daily", RecurringTaskPeriod.DAILY),
        aHabit("old", RecurringTaskPeriod.DAILY, true),
      ],
    } as never);
    apiClient.habits.habitStackFindSuitableForTimePlan.mockResolvedValue({
      entries: [
        {
          habit_stack: { ref_id: "s", period: RecurringTaskPeriod.QUARTERLY },
          habits: [{ ref_id: "in-stack" }, { ref_id: "monthly" }],
          has_uncompleted_historical_inbox_tasks: false,
        },
        {
          habit_stack: { ref_id: "s2", period: RecurringTaskPeriod.DAILY },
          habits: [{ ref_id: "skipped" }],
          has_uncompleted_historical_inbox_tasks: false,
        },
      ],
    } as never);
    apiClient.inboxTasks.inboxTaskFind.mockResolvedValue({
      entries: [{ inbox_task: { ref_id: "i" } }],
    } as never);

    expect(await loader(loaderArgs(PATH, PARAMS))).toMatchObject({
      inboxTasks: [{ ref_id: "i" }],
    });
    expect(apiClient.inboxTasks.inboxTaskFind).toHaveBeenCalledWith(
      expect.objectContaining({
        filter_namespace: ["Habit:std"],
        filter_source_entity_ref_ids: ["monthly", "old", "in-stack"],
      }),
    );
  });

  it("looks for no tasks when no habit would have them", async () => {
    withTimePlan(RecurringTaskPeriod.WEEKLY);
    apiClient.habits.habitFindSuitableForTimePlan.mockResolvedValue({
      entries: [aHabit("daily", RecurringTaskPeriod.DAILY)],
    } as never);
    apiClient.habits.habitStackFindSuitableForTimePlan.mockResolvedValue({
      entries: [],
    } as never);

    expect(await loader(loaderArgs(PATH, PARAMS))).toMatchObject({
      inboxTasks: [],
    });
    expect(apiClient.inboxTasks.inboxTaskFind).not.toHaveBeenCalled();
  });

  it("is only for daily and weekly plans", async () => {
    withTimePlan(RecurringTaskPeriod.YEARLY);

    await expect(loader(loaderArgs(PATH, PARAMS))).rejects.toMatchObject({
      status: 400,
    });
  });

  it("adds the habits and the stacks picked, and goes back to the plan", async () => {
    apiClient.timePlans.timePlanAssociateWithHabitStacks.mockResolvedValue(
      {} as never,
    );

    await expectPost(action, {
      path: PATH,
      params: PARAMS,
      form: {
        intent: "add",
        targetHabitRefIds: "x,y",
        targetHabitStackRefIds: "s",
        ...PICK,
      },
      calls: "timePlans.timePlanAssociateWithHabits",
      with: { ref_id: "tp", habit_ref_ids: ["x", "y"], ...PICK },
      to: "/app/workspace/apps/time-plans/tp?time-plan%5Bview%5D=calendar",
    });
    expect(
      apiClient.timePlans.timePlanAssociateWithHabitStacks,
    ).toHaveBeenCalledWith({
      ref_id: "tp",
      habit_stack_ref_ids: ["s"],
      ...PICK,
    });
  });

  it("adds nothing when nothing is picked", async () => {
    const result = await action(
      actionArgs(
        PATH,
        {
          intent: "add",
          targetHabitRefIds: "",
          targetHabitStackRefIds: "",
          ...PICK,
        },
        PARAMS,
      ),
    );

    expect(locationOf(result)).toBe(
      "/app/workspace/apps/time-plans/tp?time-plan%5Bview%5D=calendar",
    );
    expect(
      apiClient.timePlans.timePlanAssociateWithHabits,
    ).not.toHaveBeenCalled();
    expect(
      apiClient.timePlans.timePlanAssociateWithHabitStacks,
    ).not.toHaveBeenCalled();
  });

  it("shows what the WebAPI refused", async () => {
    apiClient.timePlans.timePlanAssociateWithHabits.mockRejectedValue(
      makeApiError(422, validationErrorBody("ref_id", "Not allowed")),
    );

    expect(
      await action(
        actionArgs(
          PATH,
          {
            intent: "add",
            targetHabitRefIds: "x",
            targetHabitStackRefIds: "",
            ...PICK,
          },
          PARAMS,
        ),
      ),
    ).toMatchObject({
      theType: "some-error-no-data",
    });
  });
});
