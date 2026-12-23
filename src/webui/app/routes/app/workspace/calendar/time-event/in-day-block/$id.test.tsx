// @vitest-environment node
import { afterEach, describe, expect, it, vi } from "vitest";
import {
  makeApiError,
  validationErrorBody,
} from "@jupiter/core/testing/api-error";
import { apiClient } from "@jupiter/core/testing/fake-api-client";
import { actionArgs, loaderArgs } from "@jupiter/core/testing/route-args";
import {
  ARCHIVE_AND_REMOVE_INTENTS,
  expectPost,
  locationOf,
  noTagsOrContacts,
  withSummaries,
} from "@jupiter/core/testing/route-cases";
import {
  BigPlanStatus,
  Difficulty,
  Eisen,
  InboxTaskStatus,
} from "@jupiter/webapi-client";
import {
  BIG_PLAN,
  HABIT,
} from "@jupiter/core/common/sub/inbox_tasks/parent-link-namespace";
import { aScoreOverview } from "@jupiter/core/gamification/testing/score";

import {
  action,
  loader,
} from "~/routes/app/workspace/calendar/time-event/in-day-block/$id";

vi.mock(
  "@jupiter/core/infra/api-clients.server",
  () => import("@jupiter/core/testing/fake-api-clients-server"),
);

const PATH =
  "/app/workspace/calendar/time-event/in-day-block/b?date=2026-06-15";
const PARAMS = { id: "b" };
const CALENDAR = "/app/workspace/calendar?date=2026-06-15";
const UNSCHEDULED = {
  schedulability: { should_change: false },
  scheduling_event_duration_mins: { should_change: false },
  scheduling_event_count: { should_change: false },
};
const SCORE = {
  record_score_result: {
    latest_task_score: 2,
    has_lucky_puppy_bonus: false,
    score_overview: aScoreOverview(),
  },
};

function withBlock(response: Record<string, unknown>) {
  withSummaries([], { big_plans: [{ ref_id: "bp" }] });
  noTagsOrContacts();
  apiClient.inboxTasks.inboxTaskFind.mockResolvedValue({
    entries: [{ inbox_task: { ref_id: "it" } }],
  } as never);
  apiClient.timeEvents.timeEventInDayBlockLoad.mockResolvedValue({
    in_day_block: { ref_id: "b" },
    ...response,
  } as never);
}

describe("the in-day time block page's loader", () => {
  it("loads a block of the schedule, with nothing more to find", async () => {
    withBlock({ schedule_event: { ref_id: "e" } });

    expect(await loader(loaderArgs(PATH, PARAMS))).toMatchObject({
      inDayBlock: { ref_id: "b" },
      scheduleEvent: { ref_id: "e" },
      allBigPlans: [{ ref_id: "bp" }],
      bigPlan: null,
      habit: null,
      chore: null,
      inboxTask: null,
      todoTask: null,
      timePlanActivity: null,
      habitInboxTasks: [],
      allTags: [],
      allContacts: [],
    });
    expect(apiClient.inboxTasks.inboxTaskFind).not.toHaveBeenCalled();
    expect(
      apiClient.timePlans.timePlanActivityLoadForPanel,
    ).not.toHaveBeenCalled();
  });

  it("finds the tasks one can work on of a habit's block", async () => {
    withBlock({ habit: { ref_id: "h" } });

    expect(await loader(loaderArgs(PATH, PARAMS))).toMatchObject({
      habit: { ref_id: "h" },
      habitInboxTasks: [{ ref_id: "it" }],
      habitInboxTaskEntries: [{ inbox_task: { ref_id: "it" } }],
    });
    expect(apiClient.inboxTasks.inboxTaskFind).toHaveBeenCalledWith({
      allow_archived: false,
      filter_just_workable: true,
      filter_namespace: [HABIT],
      filter_source_entity_ref_ids: ["h"],
    });
  });

  it("loads a big plan's block with the plan and its tasks", async () => {
    withBlock({ big_plan: { ref_id: "p" } });
    apiClient.bigPlans.bigPlanLoad.mockResolvedValue({
      big_plan: { ref_id: "p", name: "Loaded" },
    } as never);

    expect(await loader(loaderArgs(PATH, PARAMS))).toMatchObject({
      bigPlan: { ref_id: "p" },
      bigPlanInfo: { big_plan: { ref_id: "p", name: "Loaded" } },
      bigPlanInboxTasks: [{ ref_id: "it" }],
    });
    expect(apiClient.inboxTasks.inboxTaskFind).toHaveBeenCalledWith(
      expect.objectContaining({ filter_namespace: [BIG_PLAN] }),
    );
  });

  it("takes what an activity's block shows from the activity's target", async () => {
    withBlock({ time_plan_activity: { ref_id: "a" } });
    apiClient.timePlans.timePlanActivityLoadForPanel.mockResolvedValue({
      target_big_plan: { ref_id: "p" },
      target_big_plan_info: { big_plan: { ref_id: "p" } },
      target_habit_stack: { ref_id: "s" },
    } as never);

    expect(await loader(loaderArgs(PATH, PARAMS))).toMatchObject({
      timePlanActivity: { ref_id: "a" },
      bigPlan: { ref_id: "p" },
      bigPlanInfo: { big_plan: { ref_id: "p" } },
      habitStack: { ref_id: "s" },
    });
    expect(apiClient.bigPlans.bigPlanLoad).not.toHaveBeenCalled();
  });

  it("is not found for a block that is not there", async () => {
    withSummaries();
    noTagsOrContacts();
    apiClient.timeEvents.timeEventInDayBlockLoad.mockRejectedValue(
      makeApiError(404),
    );

    await expect(loader(loaderArgs(PATH, PARAMS))).rejects.toMatchObject({
      status: 404,
    });
  });
});

describe("the in-day time block page's action", () => {
  afterEach(() => {
    vi.useRealTimers();
  });

  it("moves the block, in UTC, and goes back to the calendar", async () => {
    await expectPost(action, {
      path: PATH,
      params: PARAMS,
      form: {
        intent: "update",
        userTimezone: "Europe/Bucharest",
        startDate: "2026-06-15",
        startTimeInDay: "10:00",
        durationMins: "30",
        bufferBeforeMins: "",
        bufferAfterMins: "10",
      },
      calls: "timeEvents.timeEventInDayBlockUpdate",
      with: {
        ref_id: "b",
        start_date: { should_change: true, value: "2026-06-15" },
        start_time_in_day: { should_change: true, value: "07:00" },
        duration_mins: { should_change: true, value: 30 },
        buffer_before_mins: { should_change: true, value: null },
        buffer_after_mins: { should_change: true, value: 10 },
      },
      to: CALENDAR,
    });
  });

  it.each(ARCHIVE_AND_REMOVE_INTENTS)(
    "does %s and goes back to the calendar",
    async (intent, verb) => {
      await expectPost(action, {
        path: PATH,
        params: PARAMS,
        form: { intent },
        calls: `timeEvents.timeEventInDayBlock${verb}`,
        with: { ref_id: "b" },
        to: CALENDAR,
      });
    },
  );

  describe("for a big plan", () => {
    const FIELDS = {
      bigPlanRefId: "p",
      bigPlanName: "Garden",
      bigPlanStatus: BigPlanStatus.NOT_STARTED,
      bigPlanAspect: "1",
      bigPlanChapter: "",
      bigPlanIsKey: "on",
      bigPlanEisen: Eisen.IMPORTANT,
      bigPlanDifficulty: Difficulty.HARD,
      bigPlanActionableDate: "2026-06-15",
      bigPlanDueDate: "",
      bigPlanDependencyRefIds: "d1,d2",
    };

    it("saves the plan", async () => {
      await expectPost(action, {
        path: PATH,
        params: PARAMS,
        form: { intent: "big-plan-update", ...FIELDS },
        calls: "bigPlans.bigPlanUpdate",
        with: {
          ref_id: "p",
          name: { should_change: true, value: "Garden" },
          status: { should_change: true, value: BigPlanStatus.NOT_STARTED },
          aspect_ref_id: { should_change: true, value: "1" },
          chapter_ref_id: { should_change: true, value: null },
          goal_ref_id: { should_change: false, value: null },
          is_key: { should_change: true, value: true },
          eisen: { should_change: true, value: Eisen.IMPORTANT },
          difficulty: { should_change: true, value: Difficulty.HARD },
          actionable_date: { should_change: true, value: "2026-06-15" },
          due_date: { should_change: true, value: undefined },
          dependency_ref_ids: { should_change: true, value: ["d1", "d2"] },
          ...UNSCHEDULED,
        },
        to: CALENDAR,
      });
    });

    it.each([
      ["big-plan-mark-done", BigPlanStatus.DONE],
      ["big-plan-mark-not-done", BigPlanStatus.NOT_DONE],
      ["big-plan-start", BigPlanStatus.IN_PROGRESS],
      ["big-plan-restart", BigPlanStatus.IN_PROGRESS],
      ["big-plan-block", BigPlanStatus.BLOCKED],
      ["big-plan-stop", BigPlanStatus.NOT_STARTED],
      ["big-plan-reactivate", BigPlanStatus.NOT_STARTED],
    ])("does %s by moving the plan to %s", async (intent, status) => {
      await expectPost(action, {
        path: PATH,
        params: PARAMS,
        form: { ...FIELDS, intent },
        calls: "bigPlans.bigPlanUpdate",
        with: expect.objectContaining({
          status: { should_change: true, value: status },
        }),
        to: CALENDAR,
      });
    });

    it("hands the score it earned to the calendar in a cookie", async () => {
      apiClient.bigPlans.bigPlanUpdate.mockResolvedValue(SCORE as never);

      const result = await action(
        actionArgs(PATH, { ...FIELDS, intent: "big-plan-mark-done" }, PARAMS),
      );

      expect(locationOf(result)).toBe(CALENDAR);
      expect((result as Response).headers.get("Set-Cookie")).toMatch(/score/iu);
    });
  });

  describe("for a todo task", () => {
    const FIELDS = {
      todoTaskRefId: "td",
      todoTaskName: "Call Bob",
      todoTaskStatus: InboxTaskStatus.NOT_STARTED,
      todoTaskEisen: Eisen.REGULAR,
      todoTaskDifficulty: Difficulty.EASY,
      todoTaskActionableDate: "2026-06-10",
      todoTaskDueDate: "2026-06-12",
    };

    it("saves the task, leaving the life plan alone when it is off", async () => {
      await expectPost(action, {
        path: PATH,
        params: PARAMS,
        form: { intent: "todo-task-update", ...FIELDS },
        calls: "todo.todoTaskUpdate",
        with: {
          ref_id: "td",
          name: { should_change: true, value: "Call Bob" },
          status: { should_change: true, value: InboxTaskStatus.NOT_STARTED },
          aspect_ref_id: { should_change: false },
          chapter_ref_id: { should_change: false },
          goal_ref_id: { should_change: false },
          is_key: { should_change: true, value: false },
          eisen: { should_change: true, value: Eisen.REGULAR },
          difficulty: { should_change: true, value: Difficulty.EASY },
          actionable_date: { should_change: true, value: "2026-06-10" },
          due_date: { should_change: true, value: "2026-06-12" },
          ...UNSCHEDULED,
        },
        to: CALENDAR,
      });
    });

    it("links the task to the life plan when it is on", async () => {
      await expectPost(action, {
        path: PATH,
        params: PARAMS,
        form: {
          intent: "todo-task-mark-done",
          ...FIELDS,
          todoTaskAspect: "1",
          todoTaskChapter: "c",
          todoTaskGoal: "",
        },
        calls: "todo.todoTaskUpdate",
        with: expect.objectContaining({
          status: { should_change: true, value: InboxTaskStatus.DONE },
          aspect_ref_id: { should_change: true, value: "1" },
          chapter_ref_id: { should_change: true, value: "c" },
          goal_ref_id: { should_change: true, value: undefined },
        }),
        to: CALENDAR,
      });
    });

    it("delays the task a week from today, keeping the days between", async () => {
      vi.useFakeTimers({ toFake: ["Date"] });
      vi.setSystemTime(new Date(2026, 5, 15, 12));

      await expectPost(action, {
        path: PATH,
        params: PARAMS,
        form: { intent: "todo-task-delay-1-week", ...FIELDS },
        calls: "todo.todoTaskUpdate",
        with: expect.objectContaining({
          name: { should_change: false },
          actionable_date: { should_change: true, value: "2026-06-22" },
          due_date: { should_change: true, value: "2026-06-24" },
        }),
        to: CALENDAR,
      });
    });
  });

  describe("for an inbox task", () => {
    const FIELDS = {
      inboxTaskRefId: "it",
      inboxTaskNamespace: HABIT,
      inboxTaskName: "Run",
      inboxTaskStatus: InboxTaskStatus.NOT_STARTED,
      inboxTaskIsKey: "on",
      inboxTaskEisen: Eisen.URGENT,
      inboxTaskDifficulty: Difficulty.MEDIUM,
      inboxTaskActionableDate: "",
      inboxTaskDueDate: "2026-06-16",
    };

    it("changes only the status and dates of a generated task", async () => {
      await expectPost(action, {
        path: PATH,
        params: PARAMS,
        form: { intent: "inbox-task-start", ...FIELDS },
        calls: "inboxTasks.inboxTaskUpdate",
        with: {
          ref_id: "it",
          name: { should_change: false },
          status: { should_change: true, value: InboxTaskStatus.IN_PROGRESS },
          is_key: { should_change: false },
          eisen: { should_change: false },
          difficulty: { should_change: false },
          actionable_date: { should_change: true, value: undefined },
          due_date: { should_change: true, value: "2026-06-16" },
        },
        to: CALENDAR,
      });
    });

    it("hands the score a done task earned to the calendar in a cookie", async () => {
      apiClient.inboxTasks.inboxTaskUpdate.mockResolvedValue(SCORE as never);

      const result = await action(
        actionArgs(PATH, { ...FIELDS, intent: "inbox-task-mark-done" }, PARAMS),
      );

      expect((result as Response).headers.get("Set-Cookie")).toMatch(/score/iu);
    });

    it("delays a task with only a due date to the day after", async () => {
      vi.useFakeTimers({ toFake: ["Date"] });
      vi.setSystemTime(new Date(2026, 5, 15, 12));

      await expectPost(action, {
        path: PATH,
        params: PARAMS,
        form: { intent: "inbox-task-delay-1-day", ...FIELDS },
        calls: "inboxTasks.inboxTaskUpdate",
        with: expect.objectContaining({
          status: { should_change: false },
          actionable_date: { should_change: true, value: "2026-06-16" },
          due_date: { should_change: true, value: "2026-06-16" },
        }),
        to: CALENDAR,
      });
    });
  });

  it("shows what the WebAPI refused", async () => {
    apiClient.timeEvents.timeEventInDayBlockArchive.mockRejectedValue(
      makeApiError(409, validationErrorBody("body", "Already archived")),
    );

    expect(
      await action(actionArgs(PATH, { intent: "archive" }, PARAMS)),
    ).toMatchObject({ theType: "some-error-no-data" });
  });
});
