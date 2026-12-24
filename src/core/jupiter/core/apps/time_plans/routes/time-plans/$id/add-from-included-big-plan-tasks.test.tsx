import { screen } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";
import {
  RecurringTaskPeriod,
  TimePlanActivityFeasability,
  TimePlanActivityKind,
} from "@jupiter/webapi-client";

import { makeApiError, validationErrorBody } from "#/core/testing/api-error";
import { apiClient } from "#/core/testing/fake-api-client";
import { actionArgs, loaderArgs } from "#/core/testing/route-args";
import { expectPost } from "#/core/testing/route-cases";
import { aBigPlan } from "#/core/apps/big_plans/testing/big-plan";
import { anInboxTask } from "#/core/common/sub/inbox_tasks/testing/inbox-task";
import {
  type TaskPickerPage,
  describeTaskPickerPage,
  showTaskPicker,
} from "#/core/apps/time_plans/testing/task-picker-page";
import * as page from "#/core/apps/time_plans/routes/time-plans/$id/add-from-included-big-plan-tasks";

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
  "/app/workspace/apps/time-plans/tp/add-from-included-big-plan-tasks?time-plan%5Bview%5D=calendar";

describe("adding the tasks of the big plans in a time plan", () => {
  it("loads the big plans in the plan and their tasks", async () => {
    withTimePlan(RecurringTaskPeriod.DAILY, {
      target_big_plans: [{ ref_id: "e", name: "Alpha" }],
    });
    apiClient.inboxTasks.inboxTaskFind.mockResolvedValue({
      entries: [{ inbox_task: { ref_id: "i" } }],
    } as never);

    expect(await page.loader(loaderArgs(PATH, PARAMS))).toMatchObject({
      bigPlans: [{ ref_id: "e" }],
      inboxTasks: [{ inbox_task: { ref_id: "i" } }],
    });
    expect(apiClient.inboxTasks.inboxTaskFind).toHaveBeenCalledWith(
      expect.objectContaining({
        filter_namespace: ["BigPlan:std"],
        filter_source_entity_ref_ids: ["e"],
      }),
    );
  });

  it("looks for no tasks when there are no big plans in the plan", async () => {
    withTimePlan();

    expect(await page.loader(loaderArgs(PATH, PARAMS))).toMatchObject({
      bigPlans: [],
      inboxTasks: [],
    });
    expect(apiClient.inboxTasks.inboxTaskFind).not.toHaveBeenCalled();
  });

  it("is only for daily and weekly plans", async () => {
    withTimePlan(RecurringTaskPeriod.MONTHLY);

    await expect(page.loader(loaderArgs(PATH, PARAMS))).rejects.toMatchObject({
      status: 400,
    });
  });

  it.each([
    ["add", false],
    ["add-and-override", true],
  ])("does %s, overriding the dates: %s", async (intent, override) => {
    await expectPost(page.action, {
      path: PATH,
      params: PARAMS,
      form: { intent, targetInboxTaskRefIds: "x,y", ...PICK },
      calls: "timePlans.timePlanAssociateWithInboxTasks",
      with: {
        ref_id: "tp",
        inbox_task_ref_ids: ["x", "y"],
        override_existing_dates: override,
        ...PICK,
      },
      to: "/app/workspace/apps/time-plans/tp?time-plan%5Bview%5D=calendar",
    });
  });

  it("adds none when none are picked", async () => {
    await expectPost(page.action, {
      path: PATH,
      params: PARAMS,
      form: { intent: "add", targetInboxTaskRefIds: "", ...PICK },
      calls: "timePlans.timePlanAssociateWithInboxTasks",
      with: expect.objectContaining({ inbox_task_ref_ids: [] }),
      to: "/app/workspace/apps/time-plans/tp?time-plan%5Bview%5D=calendar",
    });
  });

  it("shows what the WebAPI refused", async () => {
    apiClient.timePlans.timePlanAssociateWithInboxTasks.mockRejectedValue(
      makeApiError(422, validationErrorBody("ref_id", "Not allowed")),
    );

    expect(
      await page.action(
        actionArgs(
          PATH,
          { intent: "add", targetInboxTaskRefIds: "x", ...PICK },
          PARAMS,
        ),
      ),
    ).toMatchObject({
      theType: "some-error-no-data",
    });
  });
});

const OWNER = aBigPlan("e", "Move house");

function aboutWith(owners: unknown[]): TaskPickerPage {
  return {
    page,
    path: PATH,
    pattern:
      "/app/workspace/apps/time-plans/:id/add-from-included-big-plan-tasks",
    panelId: "time-plan-add-from-included-big-plan-tasks",
    taskOwner: "BigPlan:std:e",
    loaderData: ({ timePlan, activities, tasks }) => ({
      timePlan,
      activities,
      bigPlans: owners,
      inboxTasks: [
        ...tasks.map((inbox_task) => ({ inbox_task, big_plan: OWNER })),
        {
          inbox_task: anInboxTask("4", { name: "Someone else's" as never }),
        },
      ],
    }),
    defaultFeasability: TimePlanActivityFeasability.NICE_TO_HAVE,
    buttons: ["Add", "Add And Override Dates"],
    closeTo: "/app/workspace/apps/time-plans/tp?time-plan%5Bview%5D=calendar",
    errorCloseTo:
      "/app/workspace/apps/time-plans/tp?time-plan%5Bview%5D=calendar",
  };
}

describeTaskPickerPage(aboutWith([OWNER]));

describe("the tasks it groups", () => {
  it("are under the big plan they are of, and only those", async () => {
    showTaskPicker(aboutWith([OWNER]));

    expect(await screen.findByText("Move house")).toBeTruthy();
    expect(screen.queryByText("Someone else's")).toBeNull();
  });

  it("are none when the plan has no big plans", async () => {
    showTaskPicker(aboutWith([]));

    expect(
      await screen.findByText("No big plans are on this time plan yet."),
    ).toBeTruthy();
  });

  it("are none when its big plans have no tasks to add", async () => {
    showTaskPicker(aboutWith([aBigPlan("f", "Move house")]));

    expect(
      await screen.findByText("No big plan tasks available to add."),
    ).toBeTruthy();
  });
});
