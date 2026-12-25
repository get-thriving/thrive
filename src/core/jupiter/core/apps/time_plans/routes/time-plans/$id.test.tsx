import { screen, waitFor, within } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";
import {
  BigPlanStatus,
  InboxTaskStatus,
  RecurringTaskPeriod,
  WorkspaceFeature,
} from "@jupiter/webapi-client";

import { makeApiError, validationErrorBody } from "#/core/testing/api-error";
import { apiClient } from "#/core/testing/fake-api-client";
import { actionArgs, loaderArgs } from "#/core/testing/route-args";
import {
  ARCHIVE_AND_REMOVE_INTENTS,
  expectPost,
  noTagsOrContacts,
  publishPosts,
  withSummaries,
} from "#/core/testing/route-cases";
import * as page from "#/core/apps/time_plans/routes/time-plans/$id";
import { aBigPlan } from "#/core/apps/big_plans/testing/big-plan";
import { aChore, aChoreStack } from "#/core/apps/chores/testing/chore";
import { aHabitStack } from "#/core/apps/habits/testing/habit";
import { aJournal } from "#/core/apps/journals/testing/journal";
import { aLifePlan } from "#/core/apps/life_plan/testing/life-plan";
import {
  ACTIVITIES,
  ASPECTS,
  BIG_PLAN_STATS,
  DONENESS,
  GOALS,
  PLAN,
  TARGETS,
} from "#/core/apps/time_plans/testing/plan-world";
import { anActivity } from "#/core/apps/time_plans/testing/activity";
import { aTimePlan } from "#/core/apps/time_plans/testing/time-plan";
import { anAccessStatus } from "#/core/common/sub/access/testing/access-status";
import { anInboxTask } from "#/core/common/sub/inbox_tasks/testing/inbox-task";
import { aNote } from "#/core/common/sub/notes/testing/note";
import { anInDayBlock } from "#/core/common/sub/time_events/testing/in-day-entry";
import { type RenderRouteOptions, renderRoute } from "#/core/testing/render";
import { aWorkspace } from "#/core/workspaces/testing/workspace";

vi.mock(
  "#/core/infra/api-clients.server",
  () => import("#/core/testing/fake-api-clients-server"),
);

const PATH = "/app/workspace/apps/time-plans/tp";
const PARAMS = { id: "tp" };

function withPlan(closed: WorkspaceFeature[] = []) {
  withSummaries(closed, { big_plans: [{ ref_id: "b" }] });
  apiClient.timePlans.timePlanLoad.mockResolvedValue({
    time_plan: {
      ref_id: "tp",
      right_now: "2026-06-15",
      period: RecurringTaskPeriod.WEEKLY,
    },
    tags: [],
    note: { ref_id: "n" },
    activities: [{ ref_id: "a" }],
    target_inbox_tasks: [{ ref_id: "i" }],
    owner: { ref_id: "ada" },
  } as never);
  noTagsOrContacts();
  apiClient.journals.journalLoadForDateAndPeriod.mockResolvedValue({
    journal: { ref_id: "j" },
    sub_period_journals: [{ ref_id: "sj" }],
  } as never);
  apiClient.calendar.calendarLoadForDateAndPeriod.mockResolvedValue({
    entries: { todo_task_entries: [] },
    period_start_date: "2026-06-15",
    period_end_date: "2026-06-21",
    additional_timezones: ["UTC"],
  } as never);
  apiClient.habits.habitStackFind.mockResolvedValue({
    entries: [{ habit_stack: { ref_id: "hs" } }],
  } as never);
  apiClient.chores.choreStackFind.mockResolvedValue({
    entries: [{ chore_stack: { ref_id: "cs" } }],
  } as never);
  apiClient.habits.habitFind.mockResolvedValue({
    entries: [{ habit: { ref_id: "h" } }],
  } as never);
  apiClient.chores.choreFind.mockResolvedValue({
    entries: [{ chore: { ref_id: "c" } }],
  } as never);
}

describe("the time plan page's loader", () => {
  it("loads the plan, its journal, its calendar and what its panels pick from", async () => {
    withPlan();

    expect(await page.loader(loaderArgs(PATH, PARAMS))).toMatchObject({
      timePlan: { ref_id: "tp" },
      note: { ref_id: "n" },
      activities: [{ ref_id: "a" }],
      targetInboxTasks: [{ ref_id: "i" }],
      allBigPlans: [{ ref_id: "b" }],
      allStacks: [{ ref_id: "hs" }],
      allChoreStacks: [{ ref_id: "cs" }],
      allHabits: [{ ref_id: "h" }],
      allChores: [{ ref_id: "c" }],
      journal: { ref_id: "j" },
      subPeriodJournals: [{ ref_id: "sj" }],
      calendarEntries: { todo_task_entries: [] },
      calendarPeriodStartDate: "2026-06-15",
      calendarAdditionalTimezones: ["UTC"],
      activityTimeEventBlocks: [],
      publishEntity: null,
      accessStatus: null,
    });
    expect(
      apiClient.calendar.calendarLoadForDateAndPeriod,
    ).toHaveBeenCalledWith({
      right_now: "2026-06-15",
      period: RecurringTaskPeriod.WEEKLY,
    });
  });

  it("loads only what the workspace has on", async () => {
    withPlan([
      WorkspaceFeature.JOURNALS,
      WorkspaceFeature.SCHEDULE,
      WorkspaceFeature.HABITS,
      WorkspaceFeature.CHORES,
    ]);

    expect(await page.loader(loaderArgs(PATH, PARAMS))).toMatchObject({
      journal: undefined,
      subPeriodJournals: [],
      calendarEntries: null,
      calendarPeriodStartDate: null,
      calendarAdditionalTimezones: [],
      allStacks: [],
      allChoreStacks: [],
      allHabits: [],
      allChores: [],
    });
    expect(
      apiClient.journals.journalLoadForDateAndPeriod,
    ).not.toHaveBeenCalled();
    expect(
      apiClient.calendar.calendarLoadForDateAndPeriod,
    ).not.toHaveBeenCalled();
    expect(apiClient.habits.habitFind).not.toHaveBeenCalled();
    expect(apiClient.chores.choreFind).not.toHaveBeenCalled();
  });

  it("is not found for a plan that is not there", async () => {
    withSummaries();
    noTagsOrContacts();
    apiClient.timePlans.timePlanLoad.mockRejectedValue(makeApiError(404));

    await expect(page.loader(loaderArgs(PATH, PARAMS))).rejects.toMatchObject({
      status: 404,
    });
  });
});

describe("the time plan page's action", () => {
  it("moves the plan and links it to the life plan, staying on it", async () => {
    expect(
      await expectPost(page.action, {
        path: PATH,
        params: PARAMS,
        form: {
          intent: "change-time-config",
          rightNow: "2026-06-22",
          period: RecurringTaskPeriod.WEEKLY,
          aspectRefIds: "1, 2",
          chapterRefIds: "c",
          goalRefIds: "g",
        },
        calls: "timePlans.timePlanChangeTimeConfig",
        with: {
          ref_id: "tp",
          right_now: { should_change: true, value: "2026-06-22" },
          period: { should_change: true, value: RecurringTaskPeriod.WEEKLY },
          chapter_ref_ids: { should_change: true, value: ["c"] },
          aspect_ref_ids: { should_change: true, value: ["1", "2"] },
          goal_ref_ids: { should_change: true, value: ["g"] },
        },
        to: null,
      }),
    ).toEqual({ theType: "no-error-no-data" });
  });

  it("takes off every aspect, chapter and goal when none are picked", async () => {
    await expectPost(page.action, {
      path: PATH,
      params: PARAMS,
      form: {
        intent: "change-time-config",
        rightNow: "2026-06-22",
        period: RecurringTaskPeriod.WEEKLY,
        aspectRefIds: "",
        chapterRefIds: "",
        goalRefIds: "",
      },
      calls: "timePlans.timePlanChangeTimeConfig",
      with: expect.objectContaining({
        chapter_ref_ids: { should_change: true, value: [] },
        aspect_ref_ids: { should_change: true, value: [] },
        goal_ref_ids: { should_change: true, value: [] },
      }),
      to: null,
    });
  });

  it("leaves the life plan alone when it is off", async () => {
    await expectPost(page.action, {
      path: PATH,
      params: PARAMS,
      form: {
        intent: "change-time-config",
        rightNow: "2026-06-22",
        period: RecurringTaskPeriod.WEEKLY,
      },
      calls: "timePlans.timePlanChangeTimeConfig",
      with: expect.objectContaining({
        chapter_ref_ids: { should_change: false },
        aspect_ref_ids: { should_change: false },
        goal_ref_ids: { should_change: false },
      }),
      to: null,
    });
  });

  it("changes only the life plan of a generated plan", async () => {
    await expectPost(page.action, {
      path: PATH,
      params: PARAMS,
      form: { intent: "change-time-config-for-generated", aspectRefIds: "1" },
      calls: "timePlans.timePlanChangeTimeConfig",
      with: {
        ref_id: "tp",
        right_now: { should_change: false },
        period: { should_change: false },
        chapter_ref_ids: { should_change: false },
        aspect_ref_ids: { should_change: true, value: ["1"] },
        goal_ref_ids: { should_change: false },
      },
      to: null,
    });
  });

  it.each(ARCHIVE_AND_REMOVE_INTENTS)(
    "does %s and goes back to the time plans",
    async (intent, verb) => {
      await expectPost(page.action, {
        path: PATH,
        params: PARAMS,
        form: { intent },
        calls: `timePlans.timePlan${verb}`,
        with: { ref_id: "tp" },
        to: "/app/workspace/apps/time-plans",
      });
    },
  );

  it.each(publishPosts(PATH, PARAMS, null))(
    "does %s and stays on the plan",
    async (_, post) => {
      expect(await expectPost(page.action, post)).toEqual({
        theType: "no-error-no-data",
      });
    },
  );

  it("shows what the WebAPI refused", async () => {
    apiClient.timePlans.timePlanChangeTimeConfig.mockRejectedValue(
      makeApiError(409, validationErrorBody("body", "There is a plan already")),
    );

    expect(
      await page.action(
        actionArgs(
          PATH,
          {
            intent: "change-time-config",
            rightNow: "2026-06-22",
            period: RecurringTaskPeriod.WEEKLY,
          },
          PARAMS,
        ),
      ),
    ).toMatchObject({ theType: "some-error-no-data" });
  });
});

const PLAN_PATH = "/app/workspace/apps/time-plans/9";

// Plan-world's week, with nothing done outside of it, no plans around it and
// no journal.
const LOADED = {
  lifePlan: aLifePlan(),
  allAspects: ASPECTS,
  allChapters: [],
  allGoals: GOALS,
  allMilestones: [],
  allBigPlans: [],
  allContacts: [],
  allStacks: [],
  allChoreStacks: [],
  allHabits: [],
  allChores: [],
  timePlan: PLAN,
  tags: [],
  allTags: [],
  note: aNote(),
  activities: ACTIVITIES,
  aspects: [],
  chapters: [],
  goals: [],
  targetInboxTasks: TARGETS.inboxTasks,
  targetBigPlans: TARGETS.bigPlans,
  bigPlanStats: [...BIG_PLAN_STATS.values()],
  targetTodoTasks: TARGETS.todoTasks,
  targetHabits: TARGETS.habits,
  targetHabitStacks: [],
  targetChoreStacks: [],
  targetChores: [],
  activityDoneness: DONENESS,
  completedNontargetInboxTasks: [],
  completedNontargetBigPlans: [],
  subPeriodTimePlans: [],
  higherTimePlan: null,
  previousTimePlan: null,
  journal: undefined,
  subPeriodJournals: [],
  calendarEntries: null,
  calendarPeriodStartDate: null,
  calendarPeriodEndDate: null,
  calendarAdditionalTimezones: [],
  activityTimeEventBlocks: [],
  publishEntity: null,
  owner: { ref_id: "1", name: "Ada Lovelace" },
  accessStatus: anAccessStatus("TimePlan:std:9"),
};

function showPlan(
  options: {
    at?: string;
    children?: RenderRouteOptions["children"];
    query?: string;
    loaded?: Partial<typeof LOADED> | Record<string, unknown>;
    phone?: boolean;
    without?: WorkspaceFeature[];
  } = {},
) {
  return renderRoute(page, {
    path: `${PLAN_PATH}${options.at ?? ""}${options.query ?? ""}`,
    pattern: "/app/workspace/apps/time-plans/:id",
    children: options.children,
    phone: options.phone,
    loaderData: { ...LOADED, ...options.loaded },
    topLevelInfo:
      options.without === undefined
        ? {}
        : { workspace: aWorkspace(options.without) },
  });
}

// The habit's task is listed under the habit, which shows how it is doing.
const NAMES = ["Write the report", "Run", "Move house"];

function shown(names: string[] = NAMES): string[] {
  return names.filter((name) => screen.queryAllByText(name).length > 0);
}

describe("the page", () => {
  it("lists what is planned, with notes and time and effort", async () => {
    showPlan({ query: "?time-plan%5Bview%5D=list" });

    expect(await screen.findByText("Write the report")).toBeTruthy();
    expect(shown()).toEqual(NAMES);
    expect(screen.getByText("Notes")).toBeTruthy();
    expect(screen.getByText("Time & Effort")).toBeTruthy();
  });

  it.each([
    ["merged", "Must Do"],
    ["by-aspect", /Work/u],
    ["by-aspect-and-goals", /Run a marathon/u],
  ])("lists what is planned %s", async (grouping, heading) => {
    showPlan({
      query: `?time-plan%5Bview%5D=list&time-plan%5Bgrouping%5D=${grouping}`,
    });

    expect(await screen.findByText("Write the report")).toBeTruthy();
    expect(screen.getAllByText(heading).length).toBeGreaterThan(0);
  });

  it.each(["merged", "by-aspect", "by-aspect-and-goals"])(
    "draws what is planned on a timeline, %s",
    async (grouping) => {
      showPlan({
        query: `?time-plan%5Bview%5D=timeline&time-plan%5Bgrouping%5D=${grouping}&time-plan%5BgroupVisibility%5D=show-all`,
      });

      expect(await screen.findAllByText(/Write the report/u)).toBeTruthy();
    },
  );

  it.each(["kanban-by-eisen", "kanban"])(
    "puts the tasks on a board, %s",
    async (view) => {
      showPlan({ query: `?time-plan%5Bview%5D=${view}` });

      expect(await screen.findAllByText("Write the report")).toBeTruthy();
    },
  );

  it.each(["kanban-by-eisen", "kanban"])(
    "puts the tasks on a board on a phone, %s",
    async (view) => {
      showPlan({ query: `?time-plan%5Bview%5D=${view}`, phone: true });

      expect(
        await screen.findAllByText(/Write the report|In Progress/u),
      ).toBeTruthy();
    },
  );

  it("shows the calendar of the week", async () => {
    showPlan({ query: "?time-plan%5Bview%5D=calendar" });

    expect(await screen.findAllByText("Write the report")).toBeTruthy();
  });

  it("keeps only the activities asked for", async () => {
    showPlan({
      query:
        "?time-plan%5Bview%5D=list&time-plan%5Bfeasability%5D=must-do&time-plan%5Baspects%5D=3",
    });

    expect(await screen.findByText("Write the report")).toBeTruthy();
    expect(screen.queryByText("Run on Tuesday")).toBeNull();
  });

  it("says where to start without activities", async () => {
    showPlan({ loaded: { activities: [] } });

    expect(await screen.findByText("You Have To Start Somewhere")).toBeTruthy();
  });

  it("shows what was done outside of it, and the plans and journals around it", async () => {
    showPlan({
      query: "?time-plan%5Bview%5D=list",
      loaded: {
        completedNontargetInboxTasks: [
          anInboxTask("70", {
            name: "Fix the sink" as never,
            status: InboxTaskStatus.DONE,
          }),
        ],
        completedNontargetBigPlans: [
          aBigPlan("8", "Paint the fence", { status: BigPlanStatus.DONE }),
        ],
        subPeriodTimePlans: [
          aTimePlan("d", {
            name: "Daily plan for 2026-06-15" as never,
            period: RecurringTaskPeriod.DAILY,
          }),
        ],
        higherTimePlan: aTimePlan("m", {
          name: "Monthly plan for June" as never,
          period: RecurringTaskPeriod.MONTHLY,
        }),
        previousTimePlan: aTimePlan("w24", {
          name: "Weekly plan for 2026 W24" as never,
        }),
        journal: aJournal("j", { name: "Journal of W25" as never }),
        subPeriodJournals: [
          aJournal("jd", {
            name: "Journal of 2026-06-15" as never,
            period: RecurringTaskPeriod.DAILY,
          }),
        ],
      },
    });

    expect(await screen.findByText("Fix the sink")).toBeTruthy();
    expect(screen.getByText("Paint the fence")).toBeTruthy();
    expect(screen.getByText("Lower Time Plans")).toBeTruthy();
    expect(screen.getByText("Higher Time Plan")).toBeTruthy();
    expect(screen.getByText("Previous Time Plan")).toBeTruthy();
    expect(screen.getByText("Journal For This Plan")).toBeTruthy();
  });

  it("opens a task from its card on a phone", async () => {
    const { user } = showPlan({
      query: "?time-plan%5Bview%5D=kanban-by-eisen",
      phone: true,
    });

    await user.click(await screen.findByRole("tab", { name: /Regular/u }));
    expect(
      screen.getAllByRole("link").map((link) => link.getAttribute("href")),
    ).toContain(
      "/app/workspace/apps/time-plans/9/40?time-plan%5Bview%5D=kanban-by-eisen",
    );
  });

  it("shows what the open activity's panel loaded", async () => {
    showPlan({
      at: "/21",
      query: "?time-plan%5Bview%5D=list",
      children: [
        {
          id: "apps/time-plans/$id/$activityId",
          path: ":activityId",
          loader: () => ({
            timePlanActivity: ACTIVITIES[0],
            targetTodoTask: {
              ...TARGETS.todoTasks[0],
              name: "Write the final report",
              last_modified_time: "2026-06-16T09:00:00Z",
            },
          }),
          Component: () => <p>The activity</p>,
        },
      ],
    });

    expect(await screen.findByText("The activity")).toBeTruthy();
    expect(await screen.findByText("Write the final report")).toBeTruthy();
  });

  it("shows the calendar while a time event is being added", async () => {
    showPlan({
      at: "/new-activity-time-event",
      query: "?time-plan%5Bview%5D=list",
      children: [
        {
          path: "new-activity-time-event",
          Component: () => <p>Adding</p>,
        },
      ],
    });

    expect(await screen.findByText("Adding")).toBeTruthy();
    expect(screen.getByRole("combobox", { name: "View" })).toHaveTextContent(
      "Calendar Week",
    );
  });

  it("plans a month by its big plans, and shows how they are getting on", async () => {
    showPlan({
      query: "?time-plan%5Bview%5D=list",
      loaded: {
        timePlan: aTimePlan("9", {
          name: "Monthly plan for June" as never,
          period: RecurringTaskPeriod.MONTHLY,
          start_date: "2026-06-01" as never,
          end_date: "2026-06-30" as never,
        }),
        activities: [],
      },
    });

    expect(await screen.findByText("Progress")).toBeTruthy();
    expect(screen.queryByText("Time & Effort")).toBeNull();
    expect(
      screen
        .getAllByRole("link")
        .map((link) => link.getAttribute("href"))
        .filter((href) => href?.includes("add-from")),
    ).toEqual([
      "/app/workspace/apps/time-plans/9/add-from-current-big-plans?time-plan%5Bview%5D=list",
    ]);
  });

  it("shows a plan with nothing loaded for its targets", async () => {
    showPlan({
      query: "?time-plan%5Bview%5D=list",
      loaded: {
        targetBigPlans: null,
        bigPlanStats: null,
        targetTodoTasks: null,
        targetHabits: null,
        targetHabitStacks: null,
        targetChoreStacks: null,
        targetChores: null,
        completedNontargetBigPlans: null,
        allAspects: null,
        allChapters: null,
        allGoals: null,
        allMilestones: null,
      },
    });

    expect(await screen.findByText("Notes")).toBeTruthy();
  });

  it("shows when the activities are on the calendar", async () => {
    showPlan({
      query: "?time-plan%5Bview%5D=list",
      loaded: {
        calendarEntries: {
          schedule_event_full_days_entries: [],
          schedule_event_in_day_entries: [],
          big_plan_entries: [
            { big_plan: TARGETS.bigPlans[0], time_events: [] },
          ],
          todo_task_entries: [
            {
              todo_task: TARGETS.todoTasks[0],
              inbox_task: TARGETS.inboxTasks[0],
              time_events: [
                anInDayBlock({ owner: "InboxTask:std:40" as never }),
              ],
            },
          ],
          habit_entries: [],
          chore_entries: [],
          time_plan_activity_entries: [],
          person_occasion_entries: [],
          vacation_entries: [],
          big_plan_milestone_entries: [],
        },
        activityTimeEventBlocks: [
          anInDayBlock({
            ref_id: "31" as never,
            owner: "TimePlanActivity:std:22" as never,
          }),
          anInDayBlock({
            ref_id: "32" as never,
            owner: "TimePlanActivity:std:22" as never,
          }),
        ],
      },
    });

    expect(await screen.findByText("Write the report")).toBeTruthy();
  });

  it("lists the routines planned: a chore and the stacks", async () => {
    showPlan({
      query: "?time-plan%5Bview%5D=list",
      loaded: {
        activities: [
          anActivity("26", "Chore:std:7", { time_plan_ref_id: "9" }),
          anActivity("27", "HabitStack:std:8", { time_plan_ref_id: "9" }),
          anActivity("28", "ChoreStack:std:9", { time_plan_ref_id: "9" }),
        ],
        targetChores: [aChore("7", "Dishes")],
        targetHabitStacks: [aHabitStack("8", "Morning")],
        targetChoreStacks: [aChoreStack("9", "Tidy up")],
      },
    });

    expect(await screen.findByText("Dishes")).toBeTruthy();
    expect(screen.getByText("Morning")).toBeTruthy();
    expect(screen.getByText("Tidy up")).toBeTruthy();
  });

  it("shows the journals of the days of the plan", async () => {
    showPlan({
      query: "?time-plan%5Bview%5D=list",
      loaded: {
        subPeriodJournals: [
          aJournal("jd", { period: RecurringTaskPeriod.DAILY }),
        ],
      },
    });

    expect(await screen.findByText("Journal For This Plan")).toBeTruthy();
  });

  it("changes the view and the grouping", async () => {
    const { user } = showPlan({ query: "?time-plan%5Bview%5D=list" });

    await user.click(await screen.findByRole("combobox", { name: "View" }));
    await user.click(screen.getByRole("option", { name: /Timeline/u }));
    await waitFor(() =>
      expect(screen.getByRole("combobox", { name: "View" })).toHaveTextContent(
        "Timeline",
      ),
    );
    await user.click(screen.getByRole("combobox", { name: "Grouping" }));
    await user.click(
      screen.getByRole("option", { name: /By Aspect & Goals/u }),
    );
    await waitFor(() =>
      expect(
        screen.getByRole("combobox", { name: "Grouping" }),
      ).toHaveTextContent("By Aspect & Goals"),
    );
  });

  it("filters the activities by kind, feasability, doneness and aspect", async () => {
    const { user } = showPlan({ query: "?time-plan%5Bview%5D=list" });

    await user.click(await screen.findByRole("combobox", { name: "Filter" }));
    // Each pick goes to the URL before the next one is made.
    const option = (name: RegExp) =>
      within(screen.getByRole("listbox")).getByRole("option", { name });
    for (const name of [/Finish/u, /Must Do/u, /^Not Done/u]) {
      await user.click(option(name));
      await waitFor(() =>
        expect(option(name)).toHaveAttribute("aria-selected", "true"),
      );
    }
    await waitFor(() => expect(shown()).toEqual(["Write the report"]));
    await user.keyboard("{Escape}");

    await user.click(screen.getByRole("combobox", { name: "Aspects" }));
    await user.click(
      within(screen.getByRole("listbox")).getByRole("option", {
        name: /Health/u,
      }),
    );
    await waitFor(() => expect(shown()).toEqual([]));
  }, 20_000);

  it("shows the empty groups when asked", async () => {
    const { user } = showPlan({
      query: "?time-plan%5Bview%5D=list&time-plan%5Bgrouping%5D=by-aspect",
    });

    await screen.findByText("Write the report");
    await user.click(screen.getByRole("button", { name: "Menu" }));
    await user.click(await screen.findByRole("menuitem", { name: /Groups/u }));
    await user.click(
      await screen.findByRole("menuitem", { name: /Show all/u }),
    );
    await waitFor(() =>
      expect(screen.getAllByText(/Life/u).length).toBeGreaterThan(0),
    );
  });

  it("neither groups nor filters by the life plan without it", async () => {
    showPlan({
      query: "?time-plan%5Bview%5D=list",
      without: [WorkspaceFeature.LIFE_PLAN],
    });

    expect(await screen.findByText("Write the report")).toBeTruthy();
    expect(screen.queryByRole("combobox", { name: "Aspects" })).toBeNull();
    expect(screen.queryByRole("combobox", { name: "Grouping" })).toBeNull();
  });

  it.each([
    [404, "Could not find time plan #9!"],
    [500, "There was an error loading time plan #9. Please try again!"],
  ])("says so when the plan fails to load with %i", async (status, text) => {
    renderRoute(page, {
      path: PLAN_PATH,
      pattern: "/app/workspace/apps/time-plans/:id",
      loader: () => {
        throw new Response("", { status });
      },
    });

    expect(await screen.findByText(text)).toBeTruthy();
  });
});
