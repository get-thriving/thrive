import { screen, waitFor } from "@testing-library/react";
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
import { anInboxTask } from "#/core/common/sub/inbox_tasks/testing/inbox-task";
import {
  type TaskPickerPage,
  describeTaskPickerPage,
  field,
  showTaskPicker,
} from "#/core/apps/time_plans/testing/task-picker-page";
import * as page from "#/core/apps/time_plans/routes/time-plans/$id/add-from-generated-inbox-tasks";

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
  "/app/workspace/apps/time-plans/tp/add-from-generated-inbox-tasks?showFromPeriod=weekly&time-plan%5Bview%5D=calendar";

describe("adding generated tasks to a time plan", () => {
  it("loads the plan and the generated tasks", async () => {
    withTimePlan();
    apiClient.inboxTasks.inboxTaskFind.mockResolvedValue({
      entries: [{ inbox_task: { ref_id: "i" } }],
    } as never);

    expect(await page.loader(loaderArgs(PATH, PARAMS))).toEqual({
      timePlan: { ref_id: "tp", period: RecurringTaskPeriod.WEEKLY },
      activities: [{ ref_id: "a" }],
      inboxTasks: [{ inbox_task: { ref_id: "i" } }],
    });
    expect(apiClient.inboxTasks.inboxTaskFind).toHaveBeenCalledWith(
      expect.objectContaining({ filter_just_generated: true }),
    );
  });

  it("is not found for a plan that is not there", async () => {
    apiClient.timePlans.timePlanLoad.mockRejectedValue(makeApiError(404));

    await expect(page.loader(loaderArgs(PATH, PARAMS))).rejects.toMatchObject({
      status: 404,
    });
  });

  it("makes the tasks for the period and comes back to the same list", async () => {
    await expectPost(page.action, {
      path: PATH,
      params: PARAMS,
      form: {
        intent: "gen",
        rightNow: "2026-06-15",
        period: RecurringTaskPeriod.WEEKLY,
      },
      calls: "timePlans.timePlanGenForTimePlan",
      with: { right_now: "2026-06-15", period: [RecurringTaskPeriod.WEEKLY] },
      to: "/app/workspace/apps/time-plans/tp/add-from-generated-inbox-tasks?showFromPeriod=weekly&time-plan%5Bview%5D=calendar",
    });
  });

  it("comes back to the whole list when it showed it", async () => {
    await expectPost(page.action, {
      path: "/app/workspace/apps/time-plans/tp/add-from-generated-inbox-tasks",
      params: PARAMS,
      form: {
        intent: "gen",
        rightNow: "2026-06-15",
        period: RecurringTaskPeriod.WEEKLY,
      },
      calls: "timePlans.timePlanGenForTimePlan",
      with: expect.anything(),
      to: "/app/workspace/apps/time-plans/tp/add-from-generated-inbox-tasks",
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

  it("adds the tasks, with their dates, and goes back to the plan", async () => {
    await expectPost(page.action, {
      path: PATH,
      params: PARAMS,
      form: { intent: "add", targetInboxTaskRefIds: "x", ...PICK },
      calls: "timePlans.timePlanAssociateWithInboxTasks",
      with: {
        ref_id: "tp",
        inbox_task_ref_ids: ["x"],
        override_existing_dates: true,
        ...PICK,
      },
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

// The plan's tasks are of email tasks, which are generated and not recurring;
// besides them, a weekly metric's and a habit's.
const ABOUT: TaskPickerPage = {
  page,
  path: PATH,
  pattern: "/app/workspace/apps/time-plans/:id/add-from-generated-inbox-tasks",
  panelId: "time-plan-add-from-generated-inbox-tasks",
  taskOwner: "EmailTask:std:e",
  loaderData: ({ timePlan, activities, tasks }) => ({
    timePlan,
    activities,
    inboxTasks: [
      ...tasks,
      anInboxTask("5", {
        name: "Weigh in" as never,
        owner: "Metric:std:m" as never,
        recurring_timeline: "2026,Q2,Jun,W25" as never,
      }),
      anInboxTask("6", {
        name: "Run" as never,
        owner: "Habit:std:h" as never,
        recurring_timeline: "2026,Q2,Jun,W25,Mon" as never,
      }),
    ].map((inbox_task) => ({ inbox_task })),
  }),
  defaultFeasability: TimePlanActivityFeasability.MUST_DO,
  buttons: ["Add", "Gen"],
  closeTo: "/app/workspace/apps/time-plans/tp?time-plan%5Bview%5D=calendar",
  errorCloseTo:
    "/app/workspace/apps/time-plans/tp?time-plan%5Bview%5D=calendar",
};

describeTaskPickerPage(ABOUT);

describe("the generated tasks", () => {
  it("leave out those of todos, big plans, habits and chores", async () => {
    showTaskPicker(ABOUT);

    expect(await screen.findByText("Weigh in")).toBeTruthy();
    expect(screen.queryByText("Run")).toBeNull();
  });

  it("are of the periods from the one asked for up", async () => {
    const { user } = showTaskPicker(ABOUT);

    await user.click(
      await screen.findByRole("combobox", { name: "From Period" }),
    );
    await user.click(screen.getByRole("option", { name: "From Monthly" }));

    await waitFor(() => expect(screen.queryByText("Weigh in")).toBeNull());
    expect(screen.getByText("Now")).toBeTruthy();
  });

  it("start from the daily ones when the address does not say", async () => {
    showTaskPicker(ABOUT, { at: PATH.replace("showFromPeriod=weekly&", "") });

    expect(await screen.findByText("Weigh in")).toBeTruthy();
  });

  it("are made from the plan's start, for its period", async () => {
    showTaskPicker(ABOUT);

    await screen.findByText("Now");
    expect(field("rightNow")).toHaveValue("2026-06-15");
    expect(field("period")).toHaveValue("weekly");
  });
});
