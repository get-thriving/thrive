import { screen } from "@testing-library/react";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import { apiClient } from "@jupiter/core/testing/fake-api-client";
import { loaderArgs } from "@jupiter/core/testing/route-args";
import { renderRoute } from "@jupiter/core/testing/render";
import {
  itExplainsLoadErrors,
  recordPosts,
} from "@jupiter/core/testing/route-page";
import { aWorkspace } from "@jupiter/core/workspaces/testing/workspace";
import {
  RecurringTaskPeriod,
  WidgetType,
  WorkspaceFeature,
  HomeTabTarget,
  InboxTaskStatus,
  WidgetDimension,
} from "@jupiter/webapi-client";
import { aHabitOf, aHabitTask } from "@jupiter/core/apps/habits/testing/habit";
import {
  anInvite,
  aRequest,
} from "@jupiter/core/common/sub/access/testing/collaboration";
import {
  aGymEntry,
  anInitiative,
  anInitiativeFound,
} from "@jupiter/core/apps/initiatives/testing/initiative";
import { buildInitiativeWidgetProperties } from "@jupiter/core/home/sub/widget/root";
import {
  aBigScreenTab,
  aSmallScreenTab,
  aWidget,
  widgetConstraintsOf,
} from "@jupiter/core/home/testing/home-tab";
import type { ADate, HomeTab, HomeWidget } from "@jupiter/webapi-client";
import {
  aChapter,
  aLifePlan,
} from "@jupiter/core/apps/life_plan/testing/life-plan";
import { calendarEntriesOf } from "@jupiter/core/apps/calendar/testing/calendar";
import { aScoreOverview } from "@jupiter/core/gamification/testing/score";
import {
  aStreakHistory,
  aStreakOverview,
} from "@jupiter/core/gamification/testing/streak";

import * as page from "~/routes/app/workspace/index";

vi.mock(
  "@jupiter/core/infra/api-clients.server",
  () => import("@jupiter/core/testing/fake-api-clients-server"),
);

const PATH = "/app/workspace";

function widget(theType: WidgetType, properties: object = { kind: "none" }) {
  return { the_type: theType, properties };
}

function withWidgets(widgets: unknown[], closed: WorkspaceFeature[] = []) {
  apiClient.home.homeConfigLoad.mockResolvedValue({
    home_config: { ref_id: "h" },
    tabs: [],
    widgets,
    widget_constraints: {},
  } as never);
  apiClient.application.getSummaries.mockResolvedValue({
    workspace: aWorkspace(closed),
  } as never);
}

describe("the home page", () => {
  beforeEach(() => {
    vi.useFakeTimers({ toFake: ["Date"] });
    vi.setSystemTime(new Date(2026, 5, 15, 12));
  });

  afterEach(() => {
    vi.useRealTimers();
  });

  it("loads only the home's tabs when they show no widgets", async () => {
    withWidgets([]);

    const result = await page.loader(loaderArgs(PATH));

    expect(result).toMatchObject({
      homeConfig: { config: { ref_id: "h" }, widgets: [] },
      motd: undefined,
      habitInboxTasks: undefined,
      keyHabitResults: undefined,
      timePlanForToday: undefined,
      activeVision: undefined,
      collaborationInvites: [],
    });
    expect(apiClient.application.getSummaries).toHaveBeenCalledWith({
      include_workspace: true,
      include_life_plan: false,
      include_chapters: false,
      include_milestones: false,
      include_aspects: false,
    });
    expect(apiClient.inboxTasks.inboxTaskFind).not.toHaveBeenCalled();
    expect(apiClient.motd.mOtdGetForToday).not.toHaveBeenCalled();
  });

  it("loads what each widget shown needs", async () => {
    withWidgets([
      widget(WidgetType.MOTD),
      widget(WidgetType.RANDOM_HABIT),
      widget(WidgetType.CALENDAR_DAY),
      widget(WidgetType.GAMIFICATION_OVERVIEW),
    ]);
    apiClient.motd.mOtdGetForToday.mockResolvedValue({
      motd: { quote: "Hi" },
    } as never);
    apiClient.inboxTasks.inboxTaskFind.mockResolvedValue({
      entries: [{ ref_id: "i" }],
    } as never);
    apiClient.calendar.calendarLoadForDateAndPeriod.mockResolvedValue({
      entries: { e: 1 },
    } as never);
    apiClient.users.userLoad.mockResolvedValue({
      user_score_overview: { o: 1 },
      user_score_history: { h: 1 },
      user_streak_overview: { s: 1 },
      user_streak_history: { d: 1 },
    } as never);

    expect(await page.loader(loaderArgs(PATH))).toMatchObject({
      motd: { quote: "Hi" },
      habitInboxTasks: [{ ref_id: "i" }],
      choreInboxTasks: undefined,
      calendarEntriesForToday: { e: 1 },
      gamificationOverview: { o: 1 },
      gamificationHistory: { h: 1 },
      streakOverview: { s: 1 },
      streakHistory: { d: 1 },
    });
    expect(apiClient.inboxTasks.inboxTaskFind).toHaveBeenCalledTimes(1);
    expect(
      apiClient.calendar.calendarLoadForDateAndPeriod,
    ).toHaveBeenCalledWith({
      right_now: "2026-06-15",
      period: RecurringTaskPeriod.DAILY,
      stats_subperiod: null,
    });
  });

  it("finds the streaks of the key habits of every widget, once each", async () => {
    withWidgets([
      widget(WidgetType.KEY_HABITS_STREAKS, {
        kind: "key-habits-streaks",
        habit_ref_ids: ["h1", "h2"],
      }),
      widget(WidgetType.KEY_HABITS_STREAKS, {
        kind: "key-habits-streaks",
        habit_ref_ids: ["h2"],
      }),
    ]);
    apiClient.habits.habitFindStreaks.mockResolvedValue({
      streak_mark_earliest_date: "2025-06-15",
      streak_mark_latest_date: "2026-06-15",
      entries: [
        {
          habit: { ref_id: "h1" },
          streak_marks: [],
          streak_inactive_periods: [],
        },
      ],
    } as never);

    expect(await page.loader(loaderArgs(PATH))).toMatchObject({
      keyHabitResults: [
        {
          habit: { ref_id: "h1" },
          streakMarkEarliestDate: "2025-06-15",
          streakMarkLatestDate: "2026-06-15",
          streakMarks: [],
          streakInactivePeriods: [],
        },
      ],
    });
    expect(apiClient.habits.habitFindStreaks).toHaveBeenCalledWith({
      filter_ref_ids: ["h1", "h2"],
      include_streak_marks_earliest_date: "2025-06-15",
    });
  });

  it("asks for no streaks when no key habit was picked", async () => {
    withWidgets([
      widget(WidgetType.KEY_HABITS_STREAKS, {
        kind: "key-habits-streaks",
        habit_ref_ids: [],
      }),
    ]);

    expect(await page.loader(loaderArgs(PATH))).toMatchObject({
      keyHabitResults: [],
    });
    expect(apiClient.habits.habitFindStreaks).not.toHaveBeenCalled();
  });

  it("shows no key habits or big plans with their features off", async () => {
    withWidgets(
      [
        widget(WidgetType.KEY_HABITS_STREAKS, {
          kind: "key-habits-streaks",
          habit_ref_ids: ["h"],
        }),
        widget(WidgetType.KEY_BIG_PLANS_PROGRESS, {
          kind: "key-big-plans-progress",
          big_plan_ref_ids: ["b"],
        }),
      ],
      [WorkspaceFeature.HABITS, WorkspaceFeature.BIG_PLANS],
    );

    expect(await page.loader(loaderArgs(PATH))).toMatchObject({
      keyHabitResults: undefined,
      keyBigPlansResults: undefined,
    });
    expect(apiClient.habits.habitFindStreaks).not.toHaveBeenCalled();
    expect(apiClient.bigPlans.bigPlanFind).not.toHaveBeenCalled();
  });

  it("shows the key big plans that still have their stats", async () => {
    withWidgets([
      widget(WidgetType.KEY_BIG_PLANS_PROGRESS, {
        kind: "key-big-plans-progress",
        big_plan_ref_ids: ["b1", "b2"],
      }),
    ]);
    apiClient.bigPlans.bigPlanFind.mockResolvedValue({
      entries: [
        { big_plan: { ref_id: "b1" }, stats: { done: 1 } },
        { big_plan: { ref_id: "b2" } },
      ],
    } as never);

    expect(await page.loader(loaderArgs(PATH))).toMatchObject({
      keyBigPlansResults: [
        { bigPlan: { ref_id: "b1" }, stats: { done: 1 }, milestones: [] },
      ],
    });
    expect(apiClient.bigPlans.bigPlanFind).toHaveBeenCalledWith({
      allow_archived: false,
      include_milestones: true,
      include_stats: true,
      filter_ref_ids: ["b1", "b2"],
    });
  });

  it("loads the initiatives in progress, and each chosen one once", async () => {
    const chosen = (refId: string | null) =>
      widget(WidgetType.INITIATIVE, {
        kind: "initiative",
        initiative_ref_id: refId,
      });
    withWidgets([
      widget(WidgetType.INITIATIVES_IN_PROGRESS),
      chosen("i1"),
      chosen("i1"),
      chosen(null),
    ]);
    apiClient.initiatives.initiativeFind.mockResolvedValue({
      entries: [{ initiative: { ref_id: "i1" } }],
    } as never);

    expect(await page.loader(loaderArgs(PATH))).toMatchObject({
      initiatives: {
        inProgress: [{ initiative: { ref_id: "i1" } }],
        chosen: [{ initiative: { ref_id: "i1" } }],
      },
    });
    expect(apiClient.initiatives.initiativeFind).toHaveBeenCalledTimes(2);
    expect(apiClient.initiatives.initiativeFind).toHaveBeenCalledWith(
      expect.objectContaining({ filter_ref_ids: ["i1"] }),
    );
  });

  it("loads today's and this week's time plans, where there are ones", async () => {
    withWidgets([widget(WidgetType.TIME_PLAN_VIEW)]);
    apiClient.timePlans.timePlanLoadForTimeDateAndPeriod.mockImplementation(
      (async ({ period }: { period: RecurringTaskPeriod }) => ({
        time_plan:
          period === RecurringTaskPeriod.DAILY ? { ref_id: "today" } : null,
      })) as never,
    );
    apiClient.timePlans.timePlanLoad.mockResolvedValue({
      time_plan: { ref_id: "today" },
      activities: [],
    } as never);

    const result = await page.loader(loaderArgs(PATH));

    expect(result.timePlanForToday).toEqual({
      timePlan: { ref_id: "today" },
      activities: [],
      targetInboxTasks: [],
      targetBigPlans: [],
      targetTodoTasks: [],
      targetHabits: [],
      targetHabitStacks: [],
      targetChoreStacks: [],
      targetChores: [],
      activityDoneness: {},
    });
    expect(result.timePlanForWeek).toBeUndefined();
    expect(apiClient.timePlans.timePlanLoad).toHaveBeenCalledTimes(1);
  });

  it("shows the life vision only with both the vision and its note", async () => {
    withWidgets([widget(WidgetType.LIFE_VISION)]);
    apiClient.lifePlan.visionLoadActive.mockResolvedValue({
      vision: { ref_id: "v" },
    } as never);

    expect((await page.loader(loaderArgs(PATH))).activeVision).toBeUndefined();
    expect(apiClient.application.getSummaries).toHaveBeenCalledWith(
      expect.objectContaining({
        include_life_plan: true,
        include_chapters: false,
      }),
    );
  });

  it("loads the collaborations for the collaboration widget", async () => {
    withWidgets([widget(WidgetType.COLLABORATION)]);
    apiClient.application.findCollaborations.mockResolvedValue({
      invites: [{ ref_id: "i" }],
      incoming_requests: [],
      outgoing_requests: [{ ref_id: "o" }],
    } as never);

    expect(await page.loader(loaderArgs(PATH))).toMatchObject({
      collaborationInvites: [{ ref_id: "i" }],
      collaborationIncomingRequests: [],
      collaborationOutgoingRequests: [{ ref_id: "o" }],
    });
  });
});

describe("the home page, shown", () => {
  beforeEach(() => {
    vi.useFakeTimers({ toFake: ["Date"] });
    vi.setSystemTime(new Date("2026-06-15T09:00:00Z"));
  });

  afterEach(() => {
    vi.useRealTimers();
  });

  const SIZES = {
    big: [WidgetDimension.DIM_1X1],
    small: [WidgetDimension.DIM_1X1],
  };
  const CONSTRAINTS = {
    ...widgetConstraintsOf({
      [WidgetType.MOTD]: SIZES,
      [WidgetType.HABIT_INBOX_TASKS]: SIZES,
      [WidgetType.COLLABORATION]: SIZES,
      [WidgetType.INITIATIVES_IN_PROGRESS]: SIZES,
      [WidgetType.INITIATIVE]: SIZES,
    }),
    [WidgetType.RANDOM_CHORE]: {
      allowed_dimensions: {
        [HomeTabTarget.BIG_SCREEN]: SIZES.big,
        [HomeTabTarget.SMALL_SCREEN]: SIZES.small,
      },
      only_for_workspace_features: [WorkspaceFeature.CHORES],
    },
  };
  const MOTD = aWidget("motd", WidgetType.MOTD, WidgetDimension.DIM_1X1);
  const HABITS = aWidget(
    "habits",
    WidgetType.HABIT_INBOX_TASKS,
    WidgetDimension.DIM_2X1,
  );
  const COLLABORATION = aWidget(
    "collab",
    WidgetType.COLLABORATION,
    WidgetDimension.DIM_1X1,
  );

  function show(
    tabs: HomeTab[],
    widgets: HomeWidget[],
    options: {
      path?: string;
      phone?: boolean;
      data?: Record<string, unknown>;
      closed?: WorkspaceFeature[];
    } = {},
  ) {
    const posts = recordPosts();
    const order = (target: HomeTabTarget) =>
      tabs.filter((t) => t.target === target).map((t) => t.ref_id);
    const rendered = renderRoute(page, {
      path: options.path ?? PATH,
      phone: options.phone,
      loaderData: {
        homeConfig: {
          config: {
            order_of_tabs: {
              [HomeTabTarget.BIG_SCREEN]: order(HomeTabTarget.BIG_SCREEN),
              [HomeTabTarget.SMALL_SCREEN]: order(HomeTabTarget.SMALL_SCREEN),
            },
          },
          tabs,
          widgets,
          widgetConstraints: CONSTRAINTS,
        },
        motd: {
          quote: "Well begun is half done.",
          author: "Aristotle",
          wikiquote_link: "https://en.wikiquote.org/wiki/Aristotle",
        },
        timePlanForToday: undefined,
        timePlanForWeek: undefined,
        collaborationInvites: [],
        collaborationIncomingRequests: [],
        collaborationOutgoingRequests: [],
        ...options.data,
      },
      topLevelInfo: options.closed
        ? { workspace: aWorkspace(options.closed) }
        : undefined,
      routes: [
        {
          path: "/app/workspace/core/inbox-tasks/update-status-and-eisen",
          action: posts.action,
        },
        {
          path: "/app/workspace/core/access/:what",
          action: posts.action,
        },
      ],
    });
    return { posts, ...rendered };
  }

  it("says to make a tab when there is none for the screen", async () => {
    show([], []);

    expect(
      await screen.findByText(
        "There are no tabs to show for the big screen. You can create a new tab.",
      ),
    ).toBeTruthy();
  });

  it("shows the first tab, links to the others, and says when one is empty", async () => {
    const first = { ...aBigScreenTab("t1", [["motd"]]), name: "Main" };
    const second = { ...aBigScreenTab("t2", [[null]]), name: "Empty" };

    show([first, second] as HomeTab[], [MOTD]);

    expect(await screen.findByText(/Well begun is half done/)).toBeTruthy();
    expect(
      screen.getByRole("tab", { name: "Empty" }).getAttribute("href"),
    ).toBe("/app/workspace?tabRefId=t2");
  });

  it("shows the tab the address names", async () => {
    show(
      [aBigScreenTab("t1", [["motd"]]), aBigScreenTab("t2", [[null]])],
      [MOTD],
      { path: `${PATH}?tabRefId=t2` },
    );

    expect(
      await screen.findByText(
        "There are no widgets to show. You can create a new widget.",
      ),
    ).toBeTruthy();
    expect(screen.queryByText(/Well begun is half done/)).toBeNull();
  });

  it("says which widgets cannot be shown, and why", async () => {
    show(
      [aBigScreenTab("t1", [["chore", "odd"]])],
      [
        aWidget("chore", WidgetType.RANDOM_CHORE, WidgetDimension.DIM_1X1),
        aWidget("odd", WidgetType.LIFE_WEEKS, WidgetDimension.DIM_1X1, 1),
      ],
      { closed: [WorkspaceFeature.CHORES] },
    );

    expect(await screen.findByText("Not implemented")).toBeTruthy();
    expect(screen.getByText(/Not Available$/)).toBeTruthy();
  });

  it("marks a habit's task done from its widget, at once", async () => {
    const habit = aHabitOf("h", "Run", RecurringTaskPeriod.DAILY);
    const { posts, user } = show(
      [
        aBigScreenTab("t1", [
          ["habits", "habits"],
          ["motd", null],
        ]),
      ],
      [
        HABITS,
        {
          ...MOTD,
          geometry: { row: 0, col: 1, dimension: WidgetDimension.DIM_1X1 },
        },
      ],
      {
        data: {
          habitInboxTasks: [
            {
              inbox_task: aHabitTask("7", { due_date: "2026-06-15" as ADate }),
              habit,
              owner: { ref_id: "1", name: "Ada" },
            },
          ],
          keyHabitResults: [],
        },
      },
    );

    await user.click(await screen.findByRole("button", { name: "Mark done" }));

    await expect
      .poll(() => posts.last())
      .toEqual({
        id: "7",
        status: InboxTaskStatus.DONE,
      });
  });

  it("acknowledges an invite, and stops showing it", async () => {
    const { posts, user } = show(
      [aBigScreenTab("t1", [["collab"]])],
      [COLLABORATION],
      { data: { collaborationInvites: [anInvite("40")] } },
    );

    await user.click(await screen.findByRole("button", { name: "Mark done" }));

    await expect.poll(() => posts.last()).toEqual({ accessInviteRefId: "40" });
    expect(await screen.findByText("No Collaboration Activity")).toBeTruthy();
  });

  it("shows the initiatives in progress, and the chosen one", async () => {
    const health = anInitiativeFound(anInitiative("4", "Health"), {
      measures: [aGymEntry()],
    });
    show(
      [aBigScreenTab("t1", [["list", "one"]])],
      [
        aWidget(
          "list",
          WidgetType.INITIATIVES_IN_PROGRESS,
          WidgetDimension.DIM_1X1,
        ),
        {
          ...aWidget("one", WidgetType.INITIATIVE, WidgetDimension.DIM_1X1, 1),
          properties: buildInitiativeWidgetProperties("4"),
        },
      ],
      { data: { initiatives: { inProgress: [health], chosen: [health] } } },
    );

    expect(
      await screen.findAllByRole("link", { name: /Health/u }),
    ).toHaveLength(2);
    expect(screen.getByRole("img", { name: "Efforts: on track" })).toBeTruthy();
    expect(screen.getByText("Go to the gym")).toBeTruthy();
  });

  it("lays a phone tab out a widget a row", async () => {
    show(
      [
        aSmallScreenTab("p1", ["motd", "motd", null]),
        aSmallScreenTab("p2", [null]),
        aBigScreenTab("t1", [[null]]),
      ],
      [MOTD],
      { phone: true },
    );

    expect(await screen.findAllByText(/Well begun is half done/)).toHaveLength(
      1,
    );
    expect(screen.getAllByRole("tab")).toHaveLength(2);
  });

  it("says when a phone tab is empty, or there is none", async () => {
    show([aSmallScreenTab("p1", [null])], [], { phone: true });
    expect(
      await screen.findByText(
        "There are no widgets to show. You can create a new widget.",
      ),
    ).toBeTruthy();
  });

  it("says to make a phone tab when there is none", async () => {
    show([aBigScreenTab("t1", [[null]])], [], { phone: true });
    expect(
      await screen.findByText(
        "There are no tabs to show for the small screen. You can create a new tab.",
      ),
    ).toBeTruthy();
  });

  it("marks a habit's task not done from its widget", async () => {
    const { posts, user } = show(
      [aBigScreenTab("t1", [["habits"]])],
      [HABITS],
      {
        data: {
          habitInboxTasks: [
            {
              inbox_task: aHabitTask("7", { due_date: "2026-06-15" as ADate }),
              habit: aHabitOf("h", "Run", RecurringTaskPeriod.DAILY),
              owner: { ref_id: "1", name: "Ada" },
            },
          ],
        },
      },
    );

    await user.click(
      await screen.findByRole("button", { name: "Mark not done" }),
    );

    await expect
      .poll(() => posts.last())
      .toEqual({
        id: "7",
        status: InboxTaskStatus.NOT_DONE,
      });
  });

  it.each([
    [0, "acknowledge-invite", { accessInviteRefId: "40" }],
    [1, "cancel-invite", { accessInviteRefId: "40" }],
    [2, "accept-access", { accessRequestRefId: "50" }],
    [3, "reject-access", { accessRequestRefId: "50" }],
  ])(
    "answers the collaboration its button %s is for, with %s",
    async (index, what, sent) => {
      const asked: string[] = [];
      const posts = recordPosts();
      const { user } = renderRoute(page, {
        path: PATH,
        loaderData: {
          homeConfig: {
            config: {
              order_of_tabs: {
                [HomeTabTarget.BIG_SCREEN]: ["t1"],
                [HomeTabTarget.SMALL_SCREEN]: [],
              },
            },
            tabs: [aBigScreenTab("t1", [["collab"]])],
            widgets: [COLLABORATION],
            widgetConstraints: CONSTRAINTS,
          },
          collaborationInvites: [anInvite("40")],
          collaborationIncomingRequests: [aRequest("50")],
          collaborationOutgoingRequests: [],
        },
        routes: [
          {
            path: "/app/workspace/core/access/:what",
            action: (args) => {
              asked.push(args.params.what!);
              return posts.action(args);
            },
          },
        ],
      });

      await screen.findByText("Invites");
      const buttons = screen
        .getAllByRole("button")
        .filter((b) =>
          /^Mark (not )?done$/.test(b.getAttribute("aria-label") ?? ""),
        );
      await user.click(buttons[index]);

      await expect.poll(() => posts.last()).toEqual(sent);
      expect(asked).toEqual([what]);
    },
  );

  it("shows each kind of widget, with what it needs loaded", async () => {
    const types = Object.values(WidgetType);
    const constraints = widgetConstraintsOf(
      Object.fromEntries(types.map((t) => [t, SIZES])),
    );
    const widgets = types.map((t, row) =>
      aWidget(`w${row}`, t, WidgetDimension.DIM_1X1, row),
    );
    renderRoute(page, {
      path: PATH,
      loaderData: {
        homeConfig: {
          config: {
            order_of_tabs: {
              [HomeTabTarget.BIG_SCREEN]: ["t1"],
              [HomeTabTarget.SMALL_SCREEN]: [],
            },
          },
          tabs: [aBigScreenTab("t1", [widgets.map((w) => w.ref_id)])],
          widgets,
          widgetConstraints: constraints,
        },
        collaborationInvites: [],
        collaborationIncomingRequests: [],
        collaborationOutgoingRequests: [],
        motd: {
          quote: "Well begun is half done.",
          author: "Aristotle",
          wikiquote_link: "https://en.wikiquote.org/wiki/Aristotle",
        },
        lifePlan: aLifePlan(),
        allChapters: [
          aChapter("1", "Now", "a", "absolute-year 2025", "absolute-year 2030"),
          aChapter(
            "2",
            "Past",
            "a",
            "absolute-year 2015",
            "absolute-year 2020",
          ),
          aChapter("3", "Broken", "a", "not a date", "present"),
        ],
        allAspects: [],
        allMilestones: [],
        keyHabitResults: [],
        keyBigPlansResults: [],
        initiatives: { inProgress: [], chosen: [] },
        habitInboxTasks: [],
        choreInboxTasks: [],
        todoInboxTasks: [],
        personInboxTasks: [],
        calendarEntriesForToday: calendarEntriesOf(),
        gamificationOverview: aScoreOverview(),
        gamificationHistory: {
          daily_scores: [],
          weekly_scores: [],
          monthly_scores: [],
          quarterly_scores: [],
        },
        streakOverview: aStreakOverview(),
        streakHistory: aStreakHistory(),
      },
    });

    expect(await screen.findByText(/Now$/)).toBeTruthy();
    expect(screen.queryByText(/Past$/)).toBeNull();
    expect(screen.queryByText(/Broken$/)).toBeNull();
    expect(screen.queryByText("Not implemented")).toBeNull();
  });

  itExplainsLoadErrors(page, {
    path: PATH,
    error: "There was an error loading the workspace! Please try again!",
  });
});

describe("the home page's revalidation", () => {
  const args = (from: string, to: string) =>
    ({
      currentUrl: new URL(`http://localhost${from}`),
      nextUrl: new URL(`http://localhost${to}`),
      defaultShouldRevalidate: true,
      currentParams: {},
      nextParams: {},
    }) as never;

  it("keeps what it loaded when only the tab changes", () => {
    expect(page.shouldRevalidate(args(PATH, `${PATH}?tabRefId=t2`))).toBe(
      false,
    );
  });

  it("loads again once something elsewhere has posted", () => {
    expect(
      page.shouldRevalidate({
        ...(args(`${PATH}/home/settings`, PATH) as object),
        formMethod: "POST",
        formAction: `${PATH}/home/settings`,
      } as never),
    ).toBe(true);
  });
});
