// @vitest-environment node
import { describe, expect, it, vi } from "vitest";

import { apiClient } from "#/core/testing/fake-api-client";
import { loaderArgs } from "#/core/testing/route-args";
import { noTagsOrContacts, withSummaries } from "#/core/testing/route-cases";
import { loader } from "#/core/apps/habits/routes/habits/habits";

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
      await loader(loaderArgs("/app/workspace/apps/habits/habits")),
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

    await loader(loaderArgs("/app/workspace/apps/habits/habits"));
    await loader(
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
