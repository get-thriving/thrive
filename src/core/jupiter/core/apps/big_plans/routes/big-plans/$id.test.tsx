import { screen } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";
import type { EntityLink } from "@jupiter/webapi-client";
import {
  AccessLevel,
  InboxTaskStatus,
  WorkspaceFeature,
  BigPlanStatus,
  Eisen,
  SyncTarget,
} from "@jupiter/webapi-client";

import { makeApiError, validationErrorBody } from "#/core/testing/api-error";
import { apiClient } from "#/core/testing/fake-api-client";
import { actionArgs, loaderArgs } from "#/core/testing/route-args";
import { renderRoute } from "#/core/testing/render";
import { itExplainsLoadErrors, recordPosts } from "#/core/testing/route-page";
import {
  expectPost,
  noTagsOrContacts,
  publishPosts,
  withSummaries,
} from "#/core/testing/route-cases";
import {
  aBigPlan,
  aBigPlanMilestone,
  someBigPlanStats,
} from "#/core/apps/big_plans/testing/big-plan";
import { aLifePlan, anAspect } from "#/core/apps/life_plan/testing/life-plan";
import { anAccessStatus } from "#/core/common/sub/access/testing/access-status";
import { anInboxTask } from "#/core/common/sub/inbox_tasks/testing/inbox-task";
import { aNote } from "#/core/common/sub/notes/testing/note";
import { aWorkspace } from "#/core/workspaces/testing/workspace";
import { saveScoreAction } from "#/core/gamification/scores.server";
import { anActivity } from "#/core/apps/time_plans/testing/activity";
import { aTimePlan } from "#/core/apps/time_plans/testing/time-plan";
import { anInDayBlock } from "#/core/common/sub/time_events/testing/in-day-entry";
import {
  aCheckEntry,
  anInitiative,
} from "#/core/apps/initiatives/testing/initiative";
import * as page from "#/core/apps/big_plans/routes/big-plans/$id";
import { aScoreOverview } from "#/core/gamification/testing/score";

// Under the DOM the tests run in a response hides its Set-Cookie, so the
// score is checked where its cookie is made.
vi.mock("#/core/gamification/scores.server", async (importOriginal) => {
  const actual =
    await importOriginal<typeof import("#/core/gamification/scores.server")>();
  return { ...actual, saveScoreAction: vi.fn(actual.saveScoreAction) };
});
vi.mock(
  "#/core/infra/api-clients.server",
  () => import("#/core/testing/fake-api-clients-server"),
);

const PATH = "/app/workspace/apps/big-plans/3";
const PARAMS = { id: "3" };
const BIG_PLANS = "/app/workspace/apps/big-plans";

function withBigPlan(closed: WorkspaceFeature[]) {
  withSummaries(closed, { big_plans: [] });
  noTagsOrContacts();
  apiClient.initiatives.initiativeMeasureFindForSubject.mockResolvedValue({
    entries: [{ initiative: { ref_id: "4" } }],
  } as never);
  apiClient.bigPlans.bigPlanLoad.mockResolvedValue({
    big_plan: { ref_id: "3" },
    contacts: [],
    stats: {},
    milestones: [],
    inbox_tasks: [],
    time_event_blocks: [],
  } as never);
}

describe("the big plan page's loader", () => {
  it("loads the big plan and the time plan activities that plan it", async () => {
    withBigPlan([]);
    apiClient.timePlans.timePlanActivityFindForTarget.mockResolvedValue({
      entries: [{ ref_id: "7" }],
    } as never);

    expect(await page.loader(loaderArgs(PATH, PARAMS))).toMatchObject({
      bigPlan: { ref_id: "3" },
      milestones: [],
      contacts: [],
      location: null,
      timePlanEntries: [{ ref_id: "7" }],
      initiatives: [{ initiative: { ref_id: "4" } }],
      publishEntity: null,
    });
    expect(
      apiClient.timePlans.timePlanActivityFindForTarget,
    ).toHaveBeenCalledWith(
      expect.objectContaining({ target: "BigPlan:std:3" }),
    );
    expect(
      apiClient.initiatives.initiativeMeasureFindForSubject,
    ).toHaveBeenCalledWith({ subject: "BigPlan:std:3" });
  });

  it("asks for no time plans when the workspace has none", async () => {
    withBigPlan([WorkspaceFeature.TIME_PLANS]);

    expect(
      (await page.loader(loaderArgs(PATH, PARAMS)))?.timePlanEntries,
    ).toBeUndefined();
  });

  it("is not found for a big plan that is not there", async () => {
    withBigPlan([WorkspaceFeature.TIME_PLANS]);
    apiClient.bigPlans.bigPlanLoad.mockRejectedValue(makeApiError(404));

    await expect(page.loader(loaderArgs(PATH, PARAMS))).rejects.toMatchObject({
      status: 404,
    });
  });
});

describe("the big plan page's action", () => {
  const updateArgs = () => apiClient.bigPlans.bigPlanUpdate.mock.lastCall?.[0];

  it("saves one row, changing only its fields, and stays on the big plan", async () => {
    apiClient.bigPlans.bigPlanUpdate.mockResolvedValue({
      updated_big_plan: { ref_id: "3" },
    } as never);

    const result = await page.action(
      actionArgs(
        PATH,
        { intent: "row", row: "eisen", eisen: Eisen.URGENT },
        PARAMS,
      ),
    );

    expect(updateArgs()).toMatchObject({
      ref_id: "3",
      eisen: { should_change: true, value: Eisen.URGENT },
      name: { should_change: false },
      status: { should_change: false },
      dependency_ref_ids: { should_change: false },
    });
    expect(result).toEqual({
      theType: "no-error-some-data",
      data: { updated_big_plan: { ref_id: "3" } },
    });
  });

  it("files it under its aspect, and after the plans it depends on", async () => {
    apiClient.bigPlans.bigPlanUpdate.mockResolvedValue({} as never);

    await page.action(
      actionArgs(
        PATH,
        {
          intent: "row",
          row: "life-plan",
          aspect: "2",
          chapter: "c1",
          goal: "",
        },
        PARAMS,
      ),
    );
    expect(updateArgs()).toMatchObject({
      aspect_ref_id: { should_change: true, value: "2" },
      chapter_ref_id: { should_change: true, value: "c1" },
      goal_ref_id: { should_change: true, value: undefined },
    });

    await page.action(
      actionArgs(
        PATH,
        { intent: "row", row: "dependencies", dependencyRefIds: "1,2" },
        PARAMS,
      ),
    );
    expect(updateArgs()).toMatchObject({
      dependency_ref_ids: { should_change: true, value: ["1", "2"] },
    });
  });

  it("keeps the score earned by marking it done, to show it", async () => {
    vi.mocked(saveScoreAction).mockClear();
    apiClient.bigPlans.bigPlanUpdate.mockResolvedValue({
      updated_big_plan: { ref_id: "3" },
      record_score_result: {
        latest_task_score: 5,
        has_lucky_puppy_bonus: false,
        score_overview: aScoreOverview(),
      },
    } as never);

    const result = await page.action(
      actionArgs(
        PATH,
        { intent: "row", row: "status", status: BigPlanStatus.DONE },
        PARAMS,
      ),
    );

    expect(updateArgs()).toMatchObject({
      status: { should_change: true, value: BigPlanStatus.DONE },
    });
    expect(saveScoreAction).toHaveBeenCalledWith(
      expect.objectContaining({ latest_task_score: 5 }),
    );
    expect(result).toMatchObject({ type: "DataWithResponseInit" });
  });

  it("says what the WebAPI refused about a row", async () => {
    apiClient.bigPlans.bigPlanUpdate.mockRejectedValue(
      makeApiError(422, validationErrorBody("due_date", "Past a milestone")),
    );

    expect(
      await page.action(
        actionArgs(
          PATH,
          { intent: "row", row: "dates", dueDate: "2026-01-01" },
          PARAMS,
        ),
      ),
    ).toMatchObject({ theType: "some-error-no-data" });
  });

  it("adds a note", async () => {
    await expectPost(page.action, {
      path: PATH,
      params: PARAMS,
      form: { intent: "create-note" },
      calls: "notes.noteCreate",
      with: { owner: "BigPlan:std:3", content: [] },
      to: PATH,
    });
  });

  it.each([
    ["archive", "bigPlanArchive"],
    ["remove", "bigPlanRemove"],
  ])("does %s", async (intent, method) => {
    await expectPost(page.action, {
      path: PATH,
      params: PARAMS,
      form: { intent },
      calls: `bigPlans.${method}`,
      with: { ref_id: "3" },
      to: BIG_PLANS,
    });
  });

  it("works out the big plan's stats again", async () => {
    await expectPost(page.action, {
      path: PATH,
      params: PARAMS,
      form: { intent: "refresh-stats" },
      calls: "stats.statsDo",
      with: {
        stats_targets: [SyncTarget.BIG_PLANS],
        filter_big_plan_ref_ids: ["3"],
        filter_habit_ref_ids: undefined,
        filter_journal_ref_ids: undefined,
      },
      to: PATH,
    });
  });

  it.each(publishPosts(PATH, PARAMS))("does %s", async (_, post) => {
    await expectPost(page.action, post);
  });
});

describe("the big plan page's revalidation", () => {
  const after = (form: Record<string, string>, formAction = PATH) => {
    const formData = new FormData();
    for (const [key, value] of Object.entries(form)) {
      formData.set(key, value);
    }
    const url = new URL(PATH, "http://localhost");
    return page.shouldRevalidate!({
      currentUrl: url,
      nextUrl: url,
      currentParams: PARAMS,
      nextParams: {},
      formMethod: "POST",
      formAction,
      formData,
      defaultShouldRevalidate: true,
    } as never);
  };

  it("does not load the big plan again after a row is saved, as the row shows it", () => {
    expect(after({ intent: "row", row: "eisen", eisen: "urgent" })).toBe(false);
  });

  it("loads it again after anything else", () => {
    expect(after({ intent: "create-note" })).toBe(true);
  });

  it("loads it again after a row of a page under it, which it lists", () => {
    expect(
      after({ intent: "row", row: "name", name: "x" }, PATH + "/milestones/m1"),
    ).toBe(true);
  });
});

describe("the big plan page, shown", () => {
  const PATTERN = "/app/workspace/apps/big-plans/:id";
  const PLAN = aBigPlan("3", "Marathon");
  // The first of the Eisen tabs a phone shows.
  const TODO = anInboxTask("7", { eisen: Eisen.IMPORTANT_AND_URGENT });

  function show(
    options: {
      path?: string;
      phone?: boolean;
      loaded?: object;
      without?: WorkspaceFeature[];
    } = {},
  ) {
    const posts = recordPosts();
    const rendered = renderRoute(page, {
      path: options.path ?? PATH,
      pattern: PATTERN,
      phone: options.phone,
      loaderData: {
        bigPlan: PLAN,
        initiatives: [
          {
            initiative: anInitiative("1", "Year of health"),
            measure: aCheckEntry(),
          },
        ],
        stats: someBigPlanStats("3", 1, 0),
        aspect: anAspect("1", "Life", null),
        chapter: null,
        goal: null,
        milestones: [aBigPlanMilestone("m1", "Half way", "3", "2026-08-01")],
        inboxTasks: [TODO],
        inboxTasksTotalCnt: 1,
        inboxTasksPageSize: 20,
        tags: [],
        contacts: [],
        location: null,
        note: null,
        timeEventBlocks: [
          anInDayBlock({ owner: "BigPlan:std:3" as EntityLink }),
        ],
        timePlanEntries: [
          {
            time_plan: aTimePlan("1"),
            time_plan_activity: anActivity("a1", "BigPlan:std:3"),
          },
        ],
        lifePlan: aLifePlan(),
        allAspects: [anAspect("1", "Life", null)],
        allChapters: [],
        allGoals: [],
        allMilestones: [],
        allBigPlans: [],
        allTags: [],
        allContacts: [],
        publishEntity: null,
        owner: { ref_id: "1", name: "Ada" },
        accessStatus: anAccessStatus("BigPlan:std:3"),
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

  const at = (view: string) => `${PATH}?big-plan[inbox-tasks-view]=${view}`;

  it("shows the big plan, its milestones, its tasks and its time plans", async () => {
    show();

    expect(await screen.findByDisplayValue("Marathon")).toBeTruthy();
    expect(screen.getByText(/Half way/u)).toBeTruthy();
    expect(
      screen.getByRole("link", { name: /Task 7/u }).getAttribute("href"),
    ).toBe("/app/workspace/apps/big-plans/3/inbox-tasks/7");
    expect(
      screen
        .getAllByRole("link", { name: "New" })
        .map((link) => link.getAttribute("href")),
    ).toEqual(
      expect.arrayContaining([
        "/app/workspace/apps/big-plans/3/milestones/new",
        "/app/workspace/apps/big-plans/3/inbox-tasks/new",
      ]),
    );
    expect(
      screen
        .getAllByRole("link", { name: "Add" })
        .map((link) => link.getAttribute("href")),
    ).toContain(
      "/app/workspace/apps/time-plans/add-big-plan-to-plans?bigPlanRefId=3",
    );
  });

  it.each(["kanban-by-eisen", "kanban", "list"])(
    "shows the tasks as %s",
    async (view) => {
      show({ path: at(view) });

      expect(await screen.findByText("Task 7")).toBeTruthy();
    },
  );

  it.each(["kanban-by-eisen", "kanban"])(
    "shows the tasks as %s on a phone",
    async (view) => {
      show({ phone: true, path: at(view) });

      expect(await screen.findByText("Task 7")).toBeTruthy();
    },
  );

  it("marks a task done from the list", async () => {
    const { user, posts } = show({ path: at("list") });

    await user.click(await screen.findByRole("button", { name: "Mark done" }));

    await expect
      .poll(() => posts.last())
      .toEqual({ id: "7", status: InboxTaskStatus.DONE });
  });

  it("marks a task not done from the list", async () => {
    const { user, posts } = show({ path: at("list") });

    await user.click(
      await screen.findByRole("button", { name: "Mark not done" }),
    );

    await expect
      .poll(() => posts.last())
      .toEqual({ id: "7", status: InboxTaskStatus.NOT_DONE });
  });

  it("offers a note when there is none", async () => {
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

  it("lets no one who may only read it mark its tasks", async () => {
    show({
      path: at("list"),
      loaded: {
        accessStatus: anAccessStatus("BigPlan:std:3", AccessLevel.READER),
      },
    });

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
    notFound: "Could not find big plan with ID 3!",
    error: "There was an error loading big plan with ID 3! Please try again!",
  });
});
