import { act, fireEvent, screen } from "@testing-library/react";
import type { ComponentType, ReactNode } from "react";
import { useSearchParams } from "react-router";
import { afterEach, describe, expect, it, vi } from "vitest";
import {
  makeApiError,
  validationErrorBody,
} from "@jupiter/core/testing/api-error";
import { saveScoreAction } from "@jupiter/core/gamification/scores.server";
import { apiClient } from "@jupiter/core/testing/fake-api-client";
import { actionArgs, loaderArgs } from "@jupiter/core/testing/route-args";
import { renderRoute } from "@jupiter/core/testing/render";
import {
  itExplainsLoadErrors,
  recordPosts,
  untilSettled,
} from "@jupiter/core/testing/route-page";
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
  CHORE,
  HABIT,
} from "@jupiter/core/common/sub/inbox_tasks/parent-link-namespace";
import { aScoreOverview } from "@jupiter/core/gamification/testing/score";
import {
  aBigPlan,
  aBigPlanLoad,
  aBigPlanSummary,
} from "@jupiter/core/apps/big_plans/testing/big-plan";
import { aChore, aChoreTask } from "@jupiter/core/apps/chores/testing/chore";
import { aHabit, aHabitTask } from "@jupiter/core/apps/habits/testing/habit";
import {
  aLifePlan,
  anAspect,
} from "@jupiter/core/apps/life_plan/testing/life-plan";
import { anActivity } from "@jupiter/core/apps/time_plans/testing/activity";
import { aTodoTask } from "@jupiter/core/apps/todo/testing/todo-task";
import { anInboxTask } from "@jupiter/core/common/sub/inbox_tasks/testing/inbox-task";
import { anInDayBlock } from "@jupiter/core/common/sub/time_events/testing/in-day-entry";
import type {
  AspectSummary,
  EntityLink,
  InboxTaskLoadResult,
  TodoTaskLoadResult,
} from "@jupiter/webapi-client";

import * as page from "~/routes/app/workspace/calendar/time-event/in-day-block/$id";

vi.mock("@jupiter/core/gamification/scores.server", async (importOriginal) => {
  const actual =
    await importOriginal<
      typeof import("@jupiter/core/gamification/scores.server")
    >();
  return { ...actual, saveScoreAction: vi.fn(actual.saveScoreAction) };
});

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

    expect(await page.loader(loaderArgs(PATH, PARAMS))).toMatchObject({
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

    expect(await page.loader(loaderArgs(PATH, PARAMS))).toMatchObject({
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

  it("finds the tasks one can work on of a chore's block", async () => {
    withBlock({ chore: { ref_id: "c" } });

    expect(await page.loader(loaderArgs(PATH, PARAMS))).toMatchObject({
      chore: { ref_id: "c" },
      choreInboxTasks: [{ ref_id: "it" }],
    });
    expect(apiClient.inboxTasks.inboxTaskFind).toHaveBeenCalledWith({
      allow_archived: false,
      filter_just_workable: true,
      filter_namespace: [CHORE],
      filter_source_entity_ref_ids: ["c"],
    });
  });

  it("loads a big plan's block with the plan and its tasks", async () => {
    withBlock({ big_plan: { ref_id: "p" } });
    apiClient.bigPlans.bigPlanLoad.mockResolvedValue({
      big_plan: { ref_id: "p", name: "Loaded" },
    } as never);

    expect(await page.loader(loaderArgs(PATH, PARAMS))).toMatchObject({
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

    expect(await page.loader(loaderArgs(PATH, PARAMS))).toMatchObject({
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

    await expect(page.loader(loaderArgs(PATH, PARAMS))).rejects.toMatchObject({
      status: 404,
    });
  });
});

describe("the in-day time block page's action", () => {
  afterEach(() => {
    vi.useRealTimers();
  });

  it("moves the block, in UTC, and goes back to the calendar", async () => {
    await expectPost(page.action, {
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
      await expectPost(page.action, {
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
      await expectPost(page.action, {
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
      await expectPost(page.action, {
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

      const result = await page.action(
        actionArgs(PATH, { ...FIELDS, intent: "big-plan-mark-done" }, PARAMS),
      );

      expect(locationOf(result)).toBe(CALENDAR);
      expect(saveScoreAction).toHaveBeenCalledWith(SCORE.record_score_result);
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
      await expectPost(page.action, {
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
      await expectPost(page.action, {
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

      await expectPost(page.action, {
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
      await expectPost(page.action, {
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

      const result = await page.action(
        actionArgs(PATH, { ...FIELDS, intent: "inbox-task-mark-done" }, PARAMS),
      );

      expect(locationOf(result)).toBe(CALENDAR);
      expect(saveScoreAction).toHaveBeenCalledWith(SCORE.record_score_result);
    });

    it("delays a task with only a due date to the day after", async () => {
      vi.useFakeTimers({ toFake: ["Date"] });
      vi.setSystemTime(new Date(2026, 5, 15, 12));

      await expectPost(page.action, {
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
      await page.action(actionArgs(PATH, { intent: "archive" }, PARAMS)),
    ).toMatchObject({ theType: "some-error-no-data" });
  });
});

// The calendar beside the page, dragging the block to another slot.
function CalendarDrag({ children }: { children: ReactNode }) {
  const [, setQuery] = useSearchParams();
  return (
    <>
      {children}
      <button
        type="button"
        onClick={() =>
          setQuery(
            (prev) => {
              const next = new URLSearchParams(prev);
              next.set("sourceStartDate", "2026-06-18");
              next.set("sourceStartTimeInDay", "14:00");
              next.set("sourceDurationMins", "60");
              return next;
            },
            { replace: true },
          )
        }
      >
        Drag
      </button>
    </>
  );
}

describe("the in-day time block page, shown", () => {
  const PATTERN = "/app/workspace/calendar/time-event/in-day-block/:id";
  const MOVES = "/app/workspace/core/inbox-tasks/update-status-and-eisen";
  const PLAN = aBigPlan("p", "Move house");
  const TODO = aTodoTask("td", { name: "Write the report" as never });
  const TASK = anInboxTask("it", { name: "File the papers" as never });

  function show(
    owner: string,
    data: Record<string, unknown> = {},
    path = PATH,
    wrapper?: ComponentType<{ children: ReactNode }>,
  ) {
    const posts = recordPosts();
    const moves = recordPosts();
    const rendered = renderRoute(page, {
      path,
      pattern: PATTERN,
      loaderData: {
        rootAspect: anAspect("1", "Life", null),
        lifePlan: aLifePlan(),
        allAspects: [anAspect("1", "Life", null)] as AspectSummary[],
        allChapters: [],
        allGoals: [],
        allMilestones: [],
        allBigPlans: [],
        inDayBlock: anInDayBlock({
          ref_id: "b" as never,
          owner: owner as EntityLink,
        }),
        scheduleEvent: null,
        bigPlan: null,
        bigPlanInfo: null,
        bigPlanInboxTasks: [],
        inboxTask: null,
        inboxTaskInfo: null,
        todoTask: null,
        todoTaskInfo: null,
        habit: null,
        habitStack: null,
        habitInboxTasks: [],
        habitInboxTaskEntries: [],
        chore: null,
        choreInboxTasks: [],
        timePlanActivity: null,
        allContacts: [],
        allTags: [],
        ...data,
      },
      action: posts.action,
      routes: [{ path: MOVES, action: moves.action }],
      wrapper,
    });
    return { posts, moves, ...rendered };
  }

  it("only shows the block of a schedule event, which its event moves", async () => {
    show("ScheduleEventInDay:std:5", { scheduleEvent: { name: "Stand-up" } });

    expect(await screen.findByDisplayValue("Stand-up")).toBeTruthy();
    expect(screen.getByDisplayValue("2026-06-15")).toBeDisabled();
    expect(screen.getByRole("button", { name: "Save" })).toBeDisabled();
  });

  it("moves a habit's block, in the user's timezone", async () => {
    const { posts, user } = show("Habit:std:h", {
      habit: aHabit("h", "Run"),
    });

    await untilSettled("sourceDurationMins");
    // A tenth of a second in, the page takes the slot the calendar holds.
    await act(() => new Promise((resolve) => setTimeout(resolve, 150)));
    expect(screen.getByDisplayValue("Run")).toBeTruthy();
    await user.click(screen.getByRole("button", { name: "60m" }));
    await untilSettled("sourceDurationMins=60");
    fireEvent.change(screen.getByLabelText("Start Date"), {
      target: { value: "2026-06-16" },
    });
    fireEvent.change(screen.getByLabelText("Start Time"), {
      target: { value: "11:00" },
    });
    await untilSettled("sourceStartTimeInDay=11");
    await user.click(screen.getByRole("button", { name: "Save" }));

    await expect
      .poll(() => posts.last())
      .toMatchObject({
        intent: "update",
        userTimezone: "UTC",
        startDate: "2026-06-16",
        startTimeInDay: "11:00",
        durationMins: "60",
      });
  });

  it("follows the block as it is dragged on the calendar", async () => {
    const { user } = show(
      "Habit:std:h",
      { habit: aHabit("h", "Run") },
      PATH,
      CalendarDrag,
    );

    await untilSettled("sourceDurationMins");
    await user.click(screen.getByRole("button", { name: "Drag" }));

    expect(await screen.findByDisplayValue("14:00")).toBeTruthy();
    expect(screen.getByDisplayValue("2026-06-18")).toBeTruthy();
    expect(
      screen.getByRole("spinbutton", { name: "Duration (Mins)" }),
    ).toHaveValue(60);
  });

  it.each([
    [
      "habit",
      "Habit:std:h",
      {
        habit: aHabit("h", "Run"),
        habitInboxTasks: [
          aHabitTask("h", {
            ref_id: "t1" as never,
            name: "Run today" as never,
            due_date: "2026-06-15" as never,
          }),
        ],
        habitInboxTaskEntries: [
          {
            inbox_task: aHabitTask("h", { ref_id: "t1" as never }),
            habit: aHabit("h", "Run"),
          },
        ],
      },
      "Run today",
    ],
    [
      "chore",
      "Chore:std:c",
      {
        chore: aChore("c", "Dishes"),
        choreInboxTasks: [
          aChoreTask("c", {
            ref_id: "t1" as never,
            name: "Dishes today" as never,
            due_date: "2026-06-15" as never,
          }),
        ],
      },
      "Dishes today",
    ],
  ])(
    "marks the tasks of a %s's block done or not done",
    async (_, owner, data, task) => {
      const { moves, user } = show(owner, data);

      expect(await screen.findByText(task)).toBeTruthy();
      await untilSettled("sourceDurationMins");
      await user.click(screen.getByRole("button", { name: "Mark done" }));
      await expect
        .poll(() => moves.last())
        .toEqual({ id: "t1", status: InboxTaskStatus.DONE });
      await user.click(screen.getByRole("button", { name: "Mark not done" }));
      await expect
        .poll(() => moves.last())
        .toEqual({ id: "t1", status: InboxTaskStatus.NOT_DONE });
    },
  );

  it("shows a big plan's block with the plan, and its tasks", async () => {
    show("BigPlan:std:p", {
      bigPlan: PLAN,
      bigPlanInfo: aBigPlanLoad(PLAN),
      allBigPlans: [aBigPlanSummary(PLAN)],
      bigPlanInboxTasks: [
        anInboxTask("t1", { name: "Pack the books" as never }),
      ],
    });

    expect(await screen.findAllByText("Big Plan")).not.toHaveLength(0);
    expect(screen.getAllByDisplayValue("Move house")).not.toHaveLength(0);
    expect(screen.getByText("Pack the books")).toBeTruthy();
  });

  it("shows a todo's block with the todo", async () => {
    show("TodoTask:std:td", {
      todoTask: TODO,
      todoTaskInfo: {
        todo_task: TODO,
        inbox_task: anInboxTask("9", { name: "Write the report" as never }),
        aspect: anAspect("1", "Life", null),
        tags: [],
        contacts: [],
        time_event_blocks: [],
        owner: { ref_id: "1" },
      } as unknown as TodoTaskLoadResult,
    });

    expect(await screen.findByText("Todo Task")).toBeTruthy();
    expect(screen.getAllByDisplayValue("Write the report")).not.toHaveLength(0);
  });

  it("names an activity's block for the task it is for, and shows the task", async () => {
    show("TimePlanActivity:std:a", {
      timePlanActivity: anActivity("a", "InboxTask:std:it"),
      inboxTask: TASK,
      inboxTaskInfo: {
        inbox_task: TASK,
        owner: { ref_id: "1" },
      } as unknown as InboxTaskLoadResult,
    });

    expect(await screen.findAllByText("Inbox Task")).not.toHaveLength(0);
    expect(screen.getAllByDisplayValue("File the papers")).not.toHaveLength(0);
    expect(screen.getByDisplayValue("2026-06-15")).toBeEnabled();
  });

  it("only shows an archived block", async () => {
    show("Habit:std:h", {
      habit: aHabit("h", "Run"),
      inDayBlock: anInDayBlock({
        ref_id: "b" as never,
        owner: "Habit:std:h" as EntityLink,
        archived: true,
      }),
    });

    expect(await screen.findByDisplayValue("Run")).toBeTruthy();
    expect(screen.getByDisplayValue("2026-06-15")).toBeDisabled();
  });

  it("fails for a block of what it does not know", async () => {
    show("Vacation:std:4");

    expect(
      await screen.findByText(
        "There was an error loading time event in day block #b! Please try again!",
      ),
    ).toBeTruthy();
  });

  itExplainsLoadErrors(page, {
    path: PATH,
    pattern: PATTERN,
    notFound: "Could not find time event in day block #b!",
    error:
      "There was an error loading time event in day block #b! Please try again!",
  });
});
