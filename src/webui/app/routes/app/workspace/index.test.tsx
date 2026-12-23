// @vitest-environment node
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import { apiClient } from "@jupiter/core/testing/fake-api-client";
import { loaderArgs } from "@jupiter/core/testing/route-args";
import { aWorkspace } from "@jupiter/core/workspaces/testing/workspace";
import {
  RecurringTaskPeriod,
  WidgetType,
  WorkspaceFeature,
} from "@jupiter/webapi-client";

import { loader } from "~/routes/app/workspace/index";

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

    const result = await loader(loaderArgs(PATH));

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
    } as never);

    expect(await loader(loaderArgs(PATH))).toMatchObject({
      motd: { quote: "Hi" },
      habitInboxTasks: [{ ref_id: "i" }],
      choreInboxTasks: undefined,
      calendarEntriesForToday: { e: 1 },
      gamificationOverview: { o: 1 },
      gamificationHistory: { h: 1 },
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

    expect(await loader(loaderArgs(PATH))).toMatchObject({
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
      include_streak_marks_latest_date: "2026-06-15",
    });
  });

  it("asks for no streaks when no key habit was picked", async () => {
    withWidgets([
      widget(WidgetType.KEY_HABITS_STREAKS, {
        kind: "key-habits-streaks",
        habit_ref_ids: [],
      }),
    ]);

    expect(await loader(loaderArgs(PATH))).toMatchObject({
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

    expect(await loader(loaderArgs(PATH))).toMatchObject({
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

    expect(await loader(loaderArgs(PATH))).toMatchObject({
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

    const result = await loader(loaderArgs(PATH));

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

    expect((await loader(loaderArgs(PATH))).activeVision).toBeUndefined();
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

    expect(await loader(loaderArgs(PATH))).toMatchObject({
      collaborationInvites: [{ ref_id: "i" }],
      collaborationIncomingRequests: [],
      collaborationOutgoingRequests: [{ ref_id: "o" }],
    });
  });
});
