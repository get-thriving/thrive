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
} from "#/core/apps/time_plans/routes/time-plans/$id/add-from-current-chores";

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
  "/app/workspace/apps/time-plans/tp/add-from-current-chores?time-plan%5Bview%5D=calendar";

function aChore(refId: string, period: RecurringTaskPeriod, hasOld = false) {
  return {
    chore: { ref_id: refId, gen_params: { period } },
    has_uncompleted_historical_inbox_tasks: hasOld,
  };
}

describe("adding the current chores to a time plan", () => {
  it("loads the tasks of the chores that make them for longer than the plan, or have old ones", async () => {
    withTimePlan(RecurringTaskPeriod.WEEKLY);
    apiClient.chores.choreFindSuitableForTimePlan.mockResolvedValue({
      entries: [
        aChore("monthly", RecurringTaskPeriod.MONTHLY),
        aChore("daily", RecurringTaskPeriod.DAILY),
        aChore("old", RecurringTaskPeriod.DAILY, true),
      ],
    } as never);
    apiClient.chores.choreStackFindSuitableForTimePlan.mockResolvedValue({
      entries: [
        {
          chore_stack: { ref_id: "s", period: RecurringTaskPeriod.QUARTERLY },
          chores: [{ ref_id: "in-stack" }, { ref_id: "monthly" }],
          has_uncompleted_historical_inbox_tasks: false,
        },
        {
          chore_stack: { ref_id: "s2", period: RecurringTaskPeriod.DAILY },
          chores: [{ ref_id: "skipped" }],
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
        filter_namespace: ["Chore:std"],
        filter_source_entity_ref_ids: ["monthly", "old", "in-stack"],
      }),
    );
  });

  it("looks for no tasks when no chore would have them", async () => {
    withTimePlan(RecurringTaskPeriod.WEEKLY);
    apiClient.chores.choreFindSuitableForTimePlan.mockResolvedValue({
      entries: [aChore("daily", RecurringTaskPeriod.DAILY)],
    } as never);
    apiClient.chores.choreStackFindSuitableForTimePlan.mockResolvedValue({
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

  it("adds the chores and the stacks picked, and goes back to the plan", async () => {
    apiClient.timePlans.timePlanAssociateWithChoreStacks.mockResolvedValue(
      {} as never,
    );

    await expectPost(action, {
      path: PATH,
      params: PARAMS,
      form: {
        intent: "add",
        targetChoreRefIds: "x,y",
        targetChoreStackRefIds: "s",
        ...PICK,
      },
      calls: "timePlans.timePlanAssociateWithChores",
      with: { ref_id: "tp", chore_ref_ids: ["x", "y"], ...PICK },
      to: "/app/workspace/apps/time-plans/tp?time-plan%5Bview%5D=calendar",
    });
    expect(
      apiClient.timePlans.timePlanAssociateWithChoreStacks,
    ).toHaveBeenCalledWith({
      ref_id: "tp",
      chore_stack_ref_ids: ["s"],
      ...PICK,
    });
  });

  it("adds nothing when nothing is picked", async () => {
    const result = await action(
      actionArgs(
        PATH,
        {
          intent: "add",
          targetChoreRefIds: "",
          targetChoreStackRefIds: "",
          ...PICK,
        },
        PARAMS,
      ),
    );

    expect(locationOf(result)).toBe(
      "/app/workspace/apps/time-plans/tp?time-plan%5Bview%5D=calendar",
    );
    expect(
      apiClient.timePlans.timePlanAssociateWithChores,
    ).not.toHaveBeenCalled();
    expect(
      apiClient.timePlans.timePlanAssociateWithChoreStacks,
    ).not.toHaveBeenCalled();
  });

  it("shows what the WebAPI refused", async () => {
    apiClient.timePlans.timePlanAssociateWithChores.mockRejectedValue(
      makeApiError(422, validationErrorBody("ref_id", "Not allowed")),
    );

    expect(
      await action(
        actionArgs(
          PATH,
          {
            intent: "add",
            targetChoreRefIds: "x",
            targetChoreStackRefIds: "",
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
