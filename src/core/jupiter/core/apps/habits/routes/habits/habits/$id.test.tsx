import { screen } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";
import type {
  ADate,
  EntityId,
  EntityName,
  HabitStreakInactivePeriod,
} from "@jupiter/webapi-client";
import {
  Difficulty,
  Eisen,
  HabitRepeatsStrategy,
  InboxTaskStatus,
  WorkspaceFeature,
} from "@jupiter/webapi-client";

import { apiClient } from "#/core/testing/fake-api-client";
import { loaderArgs } from "#/core/testing/route-args";
import { renderRoute } from "#/core/testing/render";
import { itExplainsLoadErrors, recordPosts } from "#/core/testing/route-page";
import {
  expectPost,
  noTagsOrContacts,
  publishPosts,
  withSummaries,
} from "#/core/testing/route-cases";
import { aHabit, aHabitTask } from "#/core/apps/habits/testing/habit";
import { aLifePlan, anAspect } from "#/core/apps/life_plan/testing/life-plan";
import { anAccessStatus } from "#/core/common/sub/access/testing/access-status";
import { aNote } from "#/core/common/sub/notes/testing/note";
import { aWorkspace } from "#/core/workspaces/testing/workspace";
import * as page from "#/core/apps/habits/routes/habits/habits/$id";

vi.mock(
  "#/core/infra/api-clients.server",
  () => import("#/core/testing/fake-api-clients-server"),
);

const PATH = "/app/workspace/apps/habits/habits/1";
const PARAMS = { id: "1" };
const CHORES = "/app/workspace/apps/habits/habits";

function withHabit(closed: WorkspaceFeature[], stack: unknown = null) {
  withSummaries(closed);
  noTagsOrContacts();
  apiClient.habits.habitStackFind.mockResolvedValue({
    entries: [{ habit_stack: { ref_id: "s1" } }],
  } as never);
  apiClient.habits.habitLoad.mockResolvedValue({
    habit: { ref_id: "1" },
    contacts: [],
    inbox_tasks: [],
    inbox_tasks_total_cnt: 0,
    inbox_tasks_page_size: 10,
    stack,
    time_event_blocks: [],
  } as never);
}

const FIELDS = {
  intent: "update",
  name: "Run",
  eisen: Eisen.REGULAR,
  difficulty: Difficulty.EASY,
};

describe("the habit page's loader", () => {
  it("loads the habit, the page of its tasks and its time plan activities", async () => {
    withHabit([]);
    apiClient.timePlans.timePlanActivityFindForTarget.mockResolvedValue({
      entries: [{ ref_id: "7" }],
    } as never);

    const data = await page.loader(
      loaderArgs(`${PATH}?inboxTasksRetrieveOffset=20`, PARAMS),
    );

    expect(apiClient.habits.habitLoad).toHaveBeenCalledWith(
      expect.objectContaining({ ref_id: "1", inbox_task_retrieve_offset: 20 }),
    );
    expect(
      apiClient.timePlans.timePlanActivityFindForTarget,
    ).toHaveBeenCalledWith(expect.objectContaining({ target: "Habit:std:1" }));
    expect(data).toMatchObject({
      habit: { ref_id: "1" },
      allStacks: [{ ref_id: "s1" }],
      contacts: [],
      location: null,
      timePlanActivities: [{ ref_id: "7" }],
    });
  });

  it("loads the habit's streak for the last 90 days, else the days asked for", async () => {
    vi.useFakeTimers({ toFake: ["Date"] });
    vi.setSystemTime(new Date(2026, 5, 15, 10));
    withHabit([WorkspaceFeature.TIME_PLANS]);

    await page.loader(loaderArgs(PATH, PARAMS));
    await page.loader(
      loaderArgs(
        `${PATH}?viewOneIncludeStreakMarksEarliestDate=2026-01-01&viewOneIncludeStreakMarksLatestDate=2026-02-01`,
        PARAMS,
      ),
    );
    vi.useRealTimers();

    expect(apiClient.habits.habitLoad).toHaveBeenNthCalledWith(
      1,
      expect.objectContaining({
        include_streak_marks_earliest_date: "2026-03-17",
        include_streak_marks_latest_date: "2026-06-15",
      }),
    );
    expect(apiClient.habits.habitLoad).toHaveBeenNthCalledWith(
      2,
      expect.objectContaining({
        include_streak_marks_earliest_date: "2026-01-01",
        include_streak_marks_latest_date: "2026-02-01",
      }),
    );
  });

  it("offers the habit's own stack, archived as it may be", async () => {
    withHabit([WorkspaceFeature.TIME_PLANS], { ref_id: "s2", archived: true });

    const data = await page.loader(loaderArgs(PATH, PARAMS));

    expect(data?.allStacks).toEqual([
      { ref_id: "s1" },
      { ref_id: "s2", archived: true },
    ]);
    expect(data?.timePlanActivities).toBeUndefined();
  });

  it("does not offer the stack twice", async () => {
    withHabit([WorkspaceFeature.TIME_PLANS], { ref_id: "s1" });

    expect((await page.loader(loaderArgs(PATH, PARAMS)))?.allStacks).toEqual([
      { ref_id: "s1" },
    ]);
  });
});

describe("the habit page's action", () => {
  it("saves the habit, the blanks left unset", async () => {
    await expectPost(page.action, {
      path: PATH,
      params: PARAMS,
      form: { ...FIELDS, actionableFromDay: "", dueAtDay: "3", stack: "" },
      calls: "habits.habitUpdate",
      with: expect.objectContaining({
        ref_id: "1",
        name: { should_change: true, value: "Run" },
        aspect_ref_id: { should_change: false },
        stack_ref_id: { should_change: true, value: null },
        actionable_from_day: { should_change: true, value: undefined },
        due_at_day: { should_change: true, value: 3 },
        suspended: { should_change: true, value: false },
        skip_rule: { should_change: true, value: undefined },
        repeats_strategy: { should_change: true, value: undefined },
        repeats_in_period_count: { should_change: true, value: undefined },
      }),
      to: CHORES,
    });
  });

  it("files the habit under its aspect and stack, with its dates", async () => {
    await expectPost(page.action, {
      path: PATH,
      params: PARAMS,
      form: {
        ...FIELDS,
        aspect: "2",
        goal: "10",
        stack: "s1",
        skipRule: "even",
        repeatsStrategy: HabitRepeatsStrategy.SPREAD_OUT_NO_OVERLAP,
        repeatsInPeriodCount: "3",
        suspended: "on",
      },
      calls: "habits.habitUpdate",
      with: expect.objectContaining({
        aspect_ref_id: { should_change: true, value: "2" },
        chapter_ref_id: { should_change: true, value: undefined },
        goal_ref_id: { should_change: true, value: "10" },
        stack_ref_id: { should_change: true, value: "s1" },
        skip_rule: { should_change: true, value: "even" },
        repeats_strategy: {
          should_change: true,
          value: HabitRepeatsStrategy.SPREAD_OUT_NO_OVERLAP,
        },
        repeats_in_period_count: { should_change: true, value: 3 },
        suspended: { should_change: true, value: true },
      }),
      to: CHORES,
    });
  });

  it.each([
    ["gen", "habitRegen", null],
    ["archive", "habitArchive", CHORES],
    ["remove", "habitRemove", CHORES],
  ])("does %s", async (intent, method, to) => {
    await expectPost(page.action, {
      path: PATH,
      params: PARAMS,
      form: { intent },
      calls: `habits.${method}`,
      with: { ref_id: "1" },
      to,
    });
  });

  it("adds a note", async () => {
    await expectPost(page.action, {
      path: PATH,
      params: PARAMS,
      form: { intent: "create-note" },
      calls: "notes.noteCreate",
      with: { owner: "Habit:std:1", content: [] },
      to: null,
    });
  });

  it.each(publishPosts(PATH, PARAMS, null))(
    "does %s and stays where it is",
    async (_, post) => {
      expect(await expectPost(page.action, post)).toEqual({
        theType: "no-error-no-data",
      });
    },
  );
});

describe("the habit page, shown", () => {
  const PATTERN = "/app/workspace/apps/habits/habits/:id";
  const HABIT = aHabit("1", "Run");
  const SICK = {
    ref_id: "8" as EntityId,
    archived: false,
    name: "Down with a cold" as EntityName,
    habit_ref_id: "1",
    start_date: "2026-06-01" as ADate,
    end_date: "2026-06-05" as ADate,
  } as HabitStreakInactivePeriod;

  function show(
    options: {
      path?: string;
      loaded?: object;
      without?: WorkspaceFeature[];
    } = {},
  ) {
    const posts = recordPosts();
    const rendered = renderRoute(page, {
      path: options.path ?? PATH,
      pattern: PATTERN,
      loaderData: {
        habit: HABIT,
        tags: [],
        note: null,
        streakMarks: [],
        streakMarkEarliestDate: "2026-06-01",
        streakMarkLatestDate: "2026-06-15",
        streakInactivePeriods: [SICK],
        aspect: anAspect("1", "Life", null),
        chapter: null,
        goal: null,
        inboxTasks: [aHabitTask("7", { due_date: "2026-06-15" as ADate })],
        inboxTasksTotalCnt: 1,
        inboxTasksPageSize: 10,
        lifePlan: aLifePlan(),
        allAspects: [anAspect("1", "Life", null)],
        allChapters: [],
        allGoals: [],
        allMilestones: [],
        allTags: [],
        contacts: [],
        location: null,
        allContacts: [],
        allStacks: [],
        timeEventBlocks: [],
        publishEntity: null,
        owner: { ref_id: "1", name: "Ada" },
        accessStatus: anAccessStatus("Habit:std:1"),
        timePlanActivities: [],
        ...options.loaded,
      },
      action: posts.action,
      topLevelInfo:
        options.without === undefined
          ? {}
          : { workspace: aWorkspace(options.without) },
      routes: [
        {
          path: "/app/workspace/core/inbox-tasks/update-status-and-eisen",
          action: posts.action,
        },
      ],
    });
    return { ...rendered, posts };
  }

  it("shows the habit, its streak, its time plans and its tasks", async () => {
    show();

    expect(await screen.findByDisplayValue("Run")).toBeTruthy();
    expect(screen.getByText("Down with a cold")).toBeTruthy();
    expect(screen.getByText("Task 7")).toBeTruthy();
    expect(
      screen.getByRole("link", { name: "Reset Streak" }).getAttribute("href"),
    ).toBe("/app/workspace/apps/habits/habits/1/streak-inactive-periods/reset");
    expect(
      screen
        .getByRole("link", { name: "Mark Range Inactive" })
        .getAttribute("href"),
    ).toBe("/app/workspace/apps/habits/habits/1/streak-inactive-periods/new");
    expect(
      screen
        .getAllByRole("link", { name: "Add" })
        .map((link) => link.getAttribute("href")),
    ).toContain(
      "/app/workspace/apps/time-plans/add-habit-to-plans?habitRefId=1",
    );
  });

  it("keeps the streak's range on the links to its periods", async () => {
    show({ path: `${PATH}?viewOneIncludeStreakMarksEarliestDate=2026-05-01` });

    expect(
      (await screen.findByRole("link", { name: "Reset Streak" })).getAttribute(
        "href",
      ),
    ).toBe(
      "/app/workspace/apps/habits/habits/1/streak-inactive-periods/reset?viewOneIncludeStreakMarksEarliestDate=2026-05-01",
    );
  });

  it.each([
    ["Mark done", InboxTaskStatus.DONE],
    ["Mark not done", InboxTaskStatus.NOT_DONE],
  ])("can %s a task", async (button, status) => {
    const { user, posts } = show();

    await user.click(await screen.findByRole("button", { name: button }));

    await expect.poll(() => posts.last()).toEqual({ id: "7", status });
  });

  it("offers a note when there is none, and shows the one there is", async () => {
    const { user, posts } = show();

    await user.click(
      await screen.findByRole("button", { name: "Create Note" }),
    );
    await expect
      .poll(() => posts.last())
      .toMatchObject({ intent: "create-note" });
  });

  it("shows the note there is", async () => {
    show({ loaded: { note: aNote() } });

    expect(await screen.findByText(/Walk at dawn/u)).toBeTruthy();
  });

  it("changes nothing of an archived habit", async () => {
    show({ loaded: { habit: { ...HABIT, archived: true } } });

    await screen.findByText("Task 7");
    expect(screen.queryByRole("button", { name: "Mark done" })).toBeNull();
  });

  it("leaves out the time events and the time plans when they are off", async () => {
    show({ without: [WorkspaceFeature.SCHEDULE, WorkspaceFeature.TIME_PLANS] });

    await screen.findByText("Task 7");
    expect(screen.queryByRole("link", { name: "Add" })).toBeNull();
    expect(screen.queryByText("Time Events")).toBeNull();
  });

  itExplainsLoadErrors(page, {
    path: PATH,
    pattern: PATTERN,
    notFound: "Could not find habit with ID 1!",
    error: "There was an error loading habit with ID 1! Please try again!",
  });
});
