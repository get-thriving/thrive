import { screen } from "@testing-library/react";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import type { ADate, EntityId, Timestamp } from "@jupiter/webapi-client";
import { InboxTaskStatus, RecurringTaskPeriod } from "@jupiter/webapi-client";

import { apiClient } from "#/core/testing/fake-api-client";
import { loaderArgs } from "#/core/testing/route-args";
import { renderRoute } from "#/core/testing/render";
import { itExplainsLoadErrors, recordPosts } from "#/core/testing/route-page";
import { noTagsOrContacts, withSummaries } from "#/core/testing/route-cases";
import {
  aHabit,
  aHabitOf,
  aHabitStack,
  aHabitTask,
} from "#/core/apps/habits/testing/habit";
import { aGoal, anAspect } from "#/core/apps/life_plan/testing/life-plan";
import { aTag } from "#/core/common/sub/tags/testing/tag";
import * as page from "#/core/apps/habits/routes/habits/habits";

vi.mock(
  "#/core/infra/api-clients.server",
  () => import("#/core/testing/fake-api-clients-server"),
);

describe("the habits page", () => {
  it("loads the habits, their tasks and the life plan", async () => {
    withSummaries([], { aspects: [{ ref_id: "a" }] });
    noTagsOrContacts();
    apiClient.habits.habitFind.mockResolvedValue({
      entries: [{ habit: { ref_id: "1" } }],
    } as never);
    apiClient.inboxTasks.inboxTaskFind.mockResolvedValue({
      entries: [{ inbox_task: { ref_id: "40" } }],
    } as never);
    apiClient.habits.habitFindStreaks.mockResolvedValue({
      streak_mark_earliest_date: "2025-06-15",
      streak_mark_latest_date: "2026-06-15",
      entries: [
        {
          habit: { ref_id: "1" },
          streak_marks: [],
          streak_inactive_periods: [],
        },
      ],
    } as never);

    expect(
      await page.loader(loaderArgs("/app/workspace/apps/habits/habits")),
    ).toEqual({
      habits: [{ habit: { ref_id: "1" } }],
      allAspects: [{ ref_id: "a" }],
      allGoals: [],
      allTags: [],
      allContacts: [],
      habitInboxTasks: [{ inbox_task: { ref_id: "40" } }],
      keyHabitStreaks: [
        {
          habitRefId: "1",
          streakMarkEarliestDate: "2025-06-15",
          streakMarkLatestDate: "2026-06-15",
          streakMarks: [],
          inactivePeriods: [],
        },
      ],
    });
    expect(apiClient.habits.habitFindStreaks).toHaveBeenCalledWith(
      expect.objectContaining({ filter_only_key: true }),
    );
    expect(apiClient.inboxTasks.inboxTaskFind).toHaveBeenCalledWith(
      expect.objectContaining({ filter_namespace: ["Habit:std"] }),
    );
  });

  it("shows the key habits' streaks for the last year, else the days asked for", async () => {
    vi.useFakeTimers({ toFake: ["Date"] });
    vi.setSystemTime(new Date(2026, 5, 15, 10));
    withSummaries();
    noTagsOrContacts();
    apiClient.habits.habitFind.mockResolvedValue({ entries: [] } as never);
    apiClient.inboxTasks.inboxTaskFind.mockResolvedValue({
      entries: [],
    } as never);
    apiClient.habits.habitFindStreaks.mockResolvedValue({
      entries: [],
    } as never);

    await page.loader(loaderArgs("/app/workspace/apps/habits/habits"));
    await page.loader(
      loaderArgs(
        "/app/workspace/apps/habits/habits?includeStreakMarksEarliestDate=2026-01-01&includeStreakMarksLatestDate=2026-02-01",
      ),
    );
    vi.useRealTimers();

    expect(apiClient.habits.habitFindStreaks).toHaveBeenNthCalledWith(
      1,
      expect.objectContaining({
        include_streak_marks_earliest_date: "2025-06-15",
        include_streak_marks_latest_date: "2026-06-15",
      }),
    );
    expect(apiClient.habits.habitFindStreaks).toHaveBeenNthCalledWith(
      2,
      expect.objectContaining({
        include_streak_marks_earliest_date: "2026-01-01",
        include_streak_marks_latest_date: "2026-02-01",
      }),
    );
  });
});

describe("the habits page, shown", () => {
  const PATH = "/app/workspace/apps/habits/habits";
  const ME = { ref_id: "1", name: "Ada" };
  const LIFE = anAspect("1", "Life", null, ["2"]);
  const HEALTH = anAspect("2", "Health", "1");
  const RUN = aGoal("g1", "Run far", "2");
  const TAG = aTag("t", "Focus");
  const CONTACT = { ref_id: "c", name: "Grace" };
  const STACK = aHabitStack("s", "Morning", RecurringTaskPeriod.WEEKLY);

  const STRETCH = aHabit("h1", "Stretch", {
    aspect_ref_id: "2" as EntityId,
    goal_ref_id: "g1" as EntityId,
    is_key: true,
  });
  const READ = aHabitOf("h2", "Read", RecurringTaskPeriod.WEEKLY, {
    sync_pending_since: "2026-06-14T09:00:00Z" as Timestamp,
  });
  const JOURNAL = aHabitOf("h3", "Journal", RecurringTaskPeriod.MONTHLY);

  const ENTRIES = [
    {
      habit: STRETCH,
      aspect: HEALTH,
      goal: RUN,
      tags: [TAG],
      contacts: [],
      owner: ME,
    },
    {
      habit: READ,
      aspect: LIFE,
      stack: STACK,
      tags: [],
      contacts: [],
      owner: ME,
    },
    {
      habit: { ...JOURNAL, aspect_ref_id: "9" as EntityId },
      aspect: { ref_id: "9", name: "Shared" },
      tags: [],
      contacts: [CONTACT],
      owner: { ref_id: "2", name: "Grace" },
    },
  ];

  function show(
    options: { path?: string; phone?: boolean; habits?: object[] } = {},
  ) {
    const posts = recordPosts();
    const rendered = renderRoute(page, {
      path: options.path ?? PATH,
      pattern: PATH,
      phone: options.phone,
      loaderData: {
        habits: options.habits ?? ENTRIES,
        allAspects: [LIFE, HEALTH],
        allGoals: [RUN, aGoal("g2", "Sleep well", "2")],
        allTags: [TAG],
        allContacts: [CONTACT],
        keyHabitStreaks:
          options.habits === undefined
            ? [
                {
                  habitRefId: "h1",
                  streakMarkEarliestDate: "2026-06-01",
                  streakMarkLatestDate: "2026-06-15",
                  streakMarks: [],
                  inactivePeriods: [],
                },
              ]
            : [],
        habitInboxTasks: [
          {
            inbox_task: aHabitTask("7", { due_date: "2026-06-15" as ADate }),
            habit: aHabit("h9", "Floss"),
            owner: ME,
          },
        ],
      },
      routes: [
        {
          path: "/app/workspace/core/inbox-tasks/update-status-and-eisen",
          action: posts.action,
        },
      ],
    });
    return { ...rendered, posts };
  }

  beforeEach(() => {
    vi.useFakeTimers({ toFake: ["Date"] });
    vi.setSystemTime(new Date("2026-06-15T09:00:00Z"));
  });
  afterEach(() => {
    vi.useRealTimers();
  });

  it("groups the habits by aspect and goal, a column a period", async () => {
    show();

    expect(await screen.findByText("🎯 Run far")).toBeTruthy();
    expect(screen.queryByText("🎯 Sleep well")).toBeNull();
    expect(screen.getAllByText("🚫 No Goal").length).toBeGreaterThan(0);
    expect(screen.getByText("Shared")).toBeTruthy();
    expect(screen.getAllByText("Daily").length).toBeGreaterThan(0);
    expect(
      screen.getByRole("link", { name: /Morning/u }).getAttribute("href"),
    ).toBe("/app/workspace/apps/habits/stacks/s");
    expect(screen.getByText("From @Grace")).toBeTruthy();
    expect(screen.getByText("Task 7")).toBeTruthy();
  });

  it("marks the habits edited since their tasks were made", async () => {
    show();

    await screen.findByText("🎯 Run far");
    expect(
      [...document.querySelectorAll("[data-habit-sync-pending]")].map((chip) =>
        chip.getAttribute("data-habit-sync-pending"),
      ),
    ).toEqual(["h2"]);
  });

  it("shows the goals and aspects with no habits too, when asked", async () => {
    show({ path: `${PATH}?habits[group-visibility]=show-all` });

    expect(await screen.findByText("🎯 Sleep well")).toBeTruthy();
    expect(screen.getAllByText("No habits.").length).toBeGreaterThan(0);
  });

  it.each([
    ["by-aspect", "by-period", false],
    ["by-aspect", "list", false],
    ["by-aspect-and-goal", "by-period", true],
    ["by-aspect-and-goal", "list", true],
    ["flat", "by-period", false],
    ["flat", "list", false],
  ])(
    "lays the habits out %s, %s",
    async (grouping, periodBreakdown, byGoal) => {
      show({
        path: `${PATH}?habits[grouping]=${grouping}&habits[period-breakdown]=${periodBreakdown}&habits[group-visibility]=show-all`,
      });

      expect(await screen.findByText("Stretch")).toBeTruthy();
      expect(screen.getByText("Read")).toBeTruthy();
      expect(screen.queryAllByText("🚫 No Goal").length > 0).toBe(byGoal);
      expect(screen.queryAllByText("Quarterly").length > 0).toBe(
        periodBreakdown === "by-period",
      );
    },
  );

  it.each([
    ["tags", "t", "Stretch", "Read"],
    ["contacts", "c", "Journal", "Stretch"],
  ])(
    "shows only the habits with the %s picked",
    async (filter, refId, shown, hidden) => {
      show({ path: `${PATH}?habits[${filter}]=${refId}` });

      expect(await screen.findByText(shown)).toBeTruthy();
      expect(screen.queryByText(hidden)).toBeNull();
    },
  );

  it("marks a task done, and keeps it marked", async () => {
    const { user, posts } = show();

    await user.click(await screen.findByRole("button", { name: "Mark done" }));

    await expect
      .poll(() => posts.last())
      .toEqual({ id: "7", status: InboxTaskStatus.DONE });
  });

  it("says to make one when there are none", async () => {
    show({ habits: [] });

    expect(
      await screen.findByText(
        "There are no habits to show. You can create a new habit.",
      ),
    ).toBeTruthy();
  });

  it("shows the streaks, the habits and the tasks in tabs on a phone", async () => {
    const { user } = show({ phone: true });

    expect(await screen.findByText("Latest Streak")).toBeTruthy();
    await user.click(screen.getByRole("tab", { name: "Habits" }));
    expect(await screen.findByText("Stretch")).toBeTruthy();
    await user.click(screen.getByRole("tab", { name: "Tasks" }));
    expect(await screen.findByText("Task 7")).toBeTruthy();
  });

  it("says to make one on each tab of a phone when there are none", async () => {
    const { user } = show({ phone: true, habits: [] });

    expect(
      await screen.findByText(
        "There are no habits to show. You can create a new habit.",
      ),
    ).toBeTruthy();
    await user.click(screen.getByRole("tab", { name: "Habits" }));
    expect(
      await screen.findByText(
        "There are no habits to show. You can create a new habit.",
      ),
    ).toBeTruthy();
  });

  itExplainsLoadErrors(page, {
    path: PATH,
    error: "There was an error loading the habits! Please try again!",
  });
});
