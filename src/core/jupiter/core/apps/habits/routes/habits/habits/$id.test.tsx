import { screen } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";
import type {
  ADate,
  EntityId,
  EntityName,
  HabitStreakInactivePeriod,
} from "@jupiter/webapi-client";
import {
  Eisen,
  InboxTaskStatus,
  WorkspaceFeature,
} from "@jupiter/webapi-client";

import { apiClient } from "#/core/testing/fake-api-client";
import { makeApiError, validationErrorBody } from "#/core/testing/api-error";
import { actionArgs, loaderArgs } from "#/core/testing/route-args";
import { renderRoute } from "#/core/testing/render";
import { itExplainsLoadErrors, recordPosts } from "#/core/testing/route-page";
import {
  expectPost,
  noTagsOrContacts,
  publishPosts,
  withSummaries,
} from "#/core/testing/route-cases";
import { aHabit, aHabitTask } from "#/core/apps/habits/testing/habit";
import { habitPutBackUpdateArgs } from "#/core/apps/habits/sync-changes";
import { aLifePlan, anAspect } from "#/core/apps/life_plan/testing/life-plan";
import { anAccessStatus } from "#/core/common/sub/access/testing/access-status";
import { aNote } from "#/core/common/sub/notes/testing/note";
import { aRun } from "#/core/gamification/testing/streak";
import { aWorkspace } from "#/core/workspaces/testing/workspace";
import {
  aGymEntry,
  anInitiative,
} from "#/core/apps/initiatives/testing/initiative";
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
  apiClient.initiatives.initiativeMeasureFindForSubject.mockResolvedValue({
    entries: [{ initiative: { ref_id: "4" } }],
  } as never);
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
    expect(
      apiClient.initiatives.initiativeMeasureFindForSubject,
    ).toHaveBeenCalledWith({ subject: "Habit:std:1" });
    expect(data).toMatchObject({
      habit: { ref_id: "1" },
      allStacks: [{ ref_id: "s1" }],
      contacts: [],
      location: null,
      timePlanActivities: [{ ref_id: "7" }],
      initiatives: [{ initiative: { ref_id: "4" } }],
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
        include_streak_marks_latest_date: undefined,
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
  it("saves one row, changing only its fields, and stays on the habit", async () => {
    apiClient.habits.habitUpdate.mockResolvedValue({
      updated_habit: { ref_id: "1" },
    } as never);

    const result = await page.action(
      actionArgs(
        PATH,
        { intent: "row", row: "eisen", eisen: Eisen.URGENT },
        PARAMS,
      ),
    );

    expect(apiClient.habits.habitUpdate.mock.lastCall![0]).toMatchObject({
      ref_id: "1",
      eisen: { should_change: true, value: Eisen.URGENT },
      name: { should_change: false },
      skip_rule: { should_change: false },
      suspended: { should_change: false },
    });
    expect(result).toEqual({
      theType: "no-error-some-data",
      data: { updated_habit: { ref_id: "1" } },
    });
  });

  it("puts the habit back as its tasks have it, and stays on it", async () => {
    const habit = aHabit("1", "Run");
    apiClient.habits.habitLoad.mockResolvedValue({ habit } as never);
    apiClient.habits.habitUpdate.mockResolvedValue({} as never);

    const result = await page.action(
      actionArgs(PATH, { intent: "put-back" }, PARAMS),
    );

    expect(apiClient.habits.habitLoad).toHaveBeenCalledWith({
      ref_id: "1",
      allow_archived: false,
    });
    expect(apiClient.habits.habitUpdate).toHaveBeenCalledWith(
      habitPutBackUpdateArgs(habit),
    );
    expect(result).toMatchObject({ theType: "no-error-no-data" });
  });

  it("says what the WebAPI refused about a row", async () => {
    apiClient.habits.habitUpdate.mockRejectedValue(
      makeApiError(422, validationErrorBody("name", "Too long")),
    );

    expect(
      await page.action(
        actionArgs(PATH, { intent: "row", row: "name", name: "x" }, PARAMS),
      ),
    ).toMatchObject({ theType: "some-error-no-data" });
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

describe("the habit page's revalidation", () => {
  const after = (form: Record<string, string>) => {
    const formData = new FormData();
    for (const [key, value] of Object.entries(form)) {
      formData.set(key, value);
    }
    const url = new URL(PATH, "http://localhost");
    return page.shouldRevalidate!({
      currentUrl: url,
      nextUrl: url,
      currentParams: {},
      nextParams: {},
      formMethod: "POST",
      formAction: PATH,
      formData,
      defaultShouldRevalidate: true,
    } as never);
  };

  it("loads the habit again after a row its tasks copy, for the Sync section", () => {
    expect(after({ intent: "row", row: "eisen", eisen: "urgent" })).toBe(true);
  });

  it("does not after one they don't, as the row shows it", () => {
    expect(after({ intent: "row", row: "stack", stack: "" })).toBe(false);
    expect(after({ intent: "row" })).toBe(false);
  });

  it("loads it again after anything else", () => {
    expect(after({ intent: "create-note" })).toBe(true);
  });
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
        initiatives: [
          {
            initiative: anInitiative("1", "Year of health"),
            measure: aGymEntry(),
          },
        ],
        tags: [],
        note: null,
        streak: { current_run: null, best_run: aRun(12) },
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
    expect(screen.getByText("4 Jun to 15 Jun")).toBeTruthy();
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

  it("says which initiatives it is in, and can go in another", async () => {
    show();

    const row = await screen.findByRole("link", { name: /Year of health/u });
    expect(row).toHaveAttribute("href", "/app/workspace/apps/initiatives/1");
    expect(row).toHaveTextContent("On track");
    expect(
      screen
        .getByRole("link", { name: "Add To Initiative" })
        .getAttribute("href"),
    ).toMatch("/app/workspace/apps/initiatives/add?subject=");
  });

  itExplainsLoadErrors(page, {
    path: PATH,
    pattern: PATTERN,
    notFound: "Could not find habit with ID 1!",
    error: "There was an error loading habit with ID 1! Please try again!",
  });
});
