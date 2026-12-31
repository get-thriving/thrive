import { screen } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";
import {
  RecurringTaskPeriod,
  SyncTarget,
  TimePlanActivityFeasability,
  TimePlanActivityKind,
} from "@jupiter/webapi-client";

import { makeApiError, validationErrorBody } from "#/core/testing/api-error";
import { apiClient } from "#/core/testing/fake-api-client";
import { actionArgs, loaderArgs } from "#/core/testing/route-args";
import { expectPost } from "#/core/testing/route-cases";
import * as page from "#/core/apps/time_plans/routes/time-plans/$id/add-from-habit-inbox-tasks";
import { aHabit } from "#/core/apps/habits/testing/habit";
import {
  type TaskPickerPage,
  describeTaskPickerPage,
  field,
  showTaskPicker,
} from "#/core/apps/time_plans/testing/task-picker-page";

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
  "/app/workspace/apps/time-plans/tp/add-from-habit-inbox-tasks?habitRefId=e&timePlanActivityRefId=a&time-plan%5Bview%5D=calendar";

describe("adding the tasks of a habit to a time plan", () => {
  it("loads the plan, the habit and its tasks", async () => {
    withTimePlan();
    apiClient.habits.habitLoad.mockResolvedValue({
      habit: { ref_id: "e" },
    } as never);
    apiClient.inboxTasks.inboxTaskFind.mockResolvedValue({
      entries: [{ inbox_task: { ref_id: "i" } }],
    } as never);

    expect(await page.loader(loaderArgs(PATH, PARAMS))).toEqual({
      timePlan: { ref_id: "tp", period: RecurringTaskPeriod.WEEKLY },
      activities: [{ ref_id: "a" }],
      habit: { ref_id: "e" },
      inboxTasks: [{ inbox_task: { ref_id: "i" } }],
      habitRefId: "e",
      timePlanActivityRefId: "a",
    });
    expect(apiClient.inboxTasks.inboxTaskFind).toHaveBeenCalledWith(
      expect.objectContaining({
        filter_namespace: ["Habit:std"],
        filter_source_entity_ref_ids: ["e"],
      }),
    );
  });

  it("is not found for a habit that is not there", async () => {
    withTimePlan();
    apiClient.habits.habitLoad.mockRejectedValue(makeApiError(404));
    apiClient.inboxTasks.inboxTaskFind.mockResolvedValue({
      entries: [],
    } as never);

    await expect(page.loader(loaderArgs(PATH, PARAMS))).rejects.toMatchObject({
      status: 404,
    });
  });

  it("makes the habit's tasks for the period and comes back", async () => {
    await expectPost(page.action, {
      path: PATH,
      params: PARAMS,
      form: {
        intent: "gen",
        rightNow: "2026-06-15",
        period: RecurringTaskPeriod.WEEKLY,
      },
      calls: "gen.genDo",
      with: {
        gen_even_if_not_modified: false,
        today: "2026-06-15",
        gen_targets: [SyncTarget.HABITS],
        period: [RecurringTaskPeriod.WEEKLY],
        filter_habit_ref_ids: ["e"],
      },
      to: "/app/workspace/apps/time-plans/tp/add-from-habit-inbox-tasks?habitRefId=e&timePlanActivityRefId=a&time-plan%5Bview%5D=calendar",
    });
  });

  it("adds the tasks, with their dates, and goes back to the activity", async () => {
    await expectPost(page.action, {
      path: PATH,
      params: PARAMS,
      form: { intent: "add", targetInboxTaskRefIds: "x,y", ...PICK },
      calls: "timePlans.timePlanAssociateWithInboxTasks",
      with: {
        ref_id: "tp",
        inbox_task_ref_ids: ["x", "y"],
        override_existing_dates: true,
        ...PICK,
      },
      to: "/app/workspace/apps/time-plans/tp/a?time-plan%5Bview%5D=calendar",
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
          { intent: "add", targetInboxTaskRefIds: "", ...PICK },
          PARAMS,
        ),
      ),
    ).toMatchObject({
      theType: "some-error-no-data",
    });
  });
});

const RUN = aHabit("e", "Run", {
  gen_params: {
    period: RecurringTaskPeriod.WEEKLY,
    eisen: "regular",
    difficulty: "easy",
  } as never,
});

const ABOUT: TaskPickerPage = {
  page,
  path: PATH,
  pattern: "/app/workspace/apps/time-plans/:id/add-from-habit-inbox-tasks",
  panelId: "time-plan-add-from-habit-inbox-tasks",
  target: "Habit:std:e",
  loaderData: ({ timePlan, activities, tasks, activityRefId }) => ({
    timePlan,
    activities,
    habit: RUN,
    inboxTasks: tasks.map((inbox_task) => ({ inbox_task, habit: RUN })),
    habitRefId: "e",
    timePlanActivityRefId: activityRefId,
  }),
  defaultFeasability: TimePlanActivityFeasability.MUST_DO,
  buttons: ["Add", "Gen"],
  closeTo: "/app/workspace/apps/time-plans/tp/a?time-plan%5Bview%5D=calendar",
  errorCloseTo:
    "/app/workspace/apps/time-plans/tp?time-plan%5Bview%5D=calendar",
};

describeTaskPickerPage(ABOUT);

describe("making the habit's tasks", () => {
  it("starts from the plan's start and the habit's period", async () => {
    showTaskPicker(ABOUT);

    await screen.findByText("Now");
    expect(field("rightNow")).toHaveValue("2026-06-15");
    expect(field("period")).toHaveValue(RecurringTaskPeriod.WEEKLY);
  });

  it("is not done in an archived plan", async () => {
    showTaskPicker(ABOUT, { archived: true });

    await screen.findByText("Now");
    expect(field("rightNow")).toBeDisabled();
  });
});
