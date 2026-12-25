import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import { makeApiError } from "@jupiter/core/testing/api-error";
import { apiClient } from "@jupiter/core/testing/fake-api-client";
import { loaderArgs } from "@jupiter/core/testing/route-args";
import { aHabit, aHabitStack } from "@jupiter/core/apps/habits/testing/habit";
import { anInboxTask } from "@jupiter/core/common/sub/inbox_tasks/testing/inbox-task";
import { NamedEntityTag } from "@jupiter/webapi-client";

import { itIsAPublishedPage } from "~/testing/published-page";
import * as page from "~/routes/publish/habit/$externalId";

const { loader } = page;

vi.mock(
  "@jupiter/core/infra/api-clients.server",
  () => import("@jupiter/core/testing/fake-api-clients-server"),
);

const LOADED = {
  habit: { name: "Run", last_modified_time: "2026-06-15T09:00:00Z" },
  aspect: { ref_id: "a" },
  inbox_tasks: [{ ref_id: "t" }],
  inbox_tasks_total_cnt: 1,
  inbox_tasks_page_size: 20,
  streak_marks: [{ date: "2026-06-14" }],
  streak_mark_earliest_date: "2026-03-17",
  streak_mark_latest_date: "2026-06-15",
  streak_inactive_periods: [],
};

function load(query = "") {
  return loader(
    loaderArgs(`/publish/habit/ext${query}`, { externalId: "ext" }),
  );
}

describe("the published habit", () => {
  beforeEach(() => {
    vi.useFakeTimers({ toFake: ["Date"] });
    vi.setSystemTime(new Date("2026-06-15T12:00:00Z"));
    apiClient.habits.habitLoadPublic.mockResolvedValue(LOADED as never);
  });

  afterEach(() => {
    vi.useRealTimers();
  });

  it("shows the streak of the last 90 days unless asked for others", async () => {
    const result = await load();

    expect(apiClient.habits.habitLoadPublic).toHaveBeenCalledWith({
      external_id: "ext",
      inbox_task_retrieve_offset: undefined,
      include_streak_marks_earliest_date: "2026-03-17",
      include_streak_marks_latest_date: "2026-06-15",
    });
    expect(result).toMatchObject({
      habit: LOADED.habit,
      inboxTasks: LOADED.inbox_tasks,
      inboxTasksTotalCnt: 1,
      inboxTasksPageSize: 20,
      streakMarks: LOADED.streak_marks,
      streakMarkEarliestDate: "2026-03-17",
      streakMarkLatestDate: "2026-06-15",
      streakInactivePeriods: [],
    });
    expect(result?.pageMeta).toMatchObject({ name: "Run" });
  });

  it("fills in what the owner did not share", async () => {
    expect(await load()).toMatchObject({
      tags: [],
      contacts: [],
      location: null,
      note: null,
      chapter: null,
      goal: null,
      stack: null,
    });
  });

  it("shows the days and the page of tasks asked for", async () => {
    await load(
      "?inboxTasksRetrieveOffset=20&viewOneIncludeStreakMarksEarliestDate=2026-01-01&viewOneIncludeStreakMarksLatestDate=2026-02-01",
    );

    expect(apiClient.habits.habitLoadPublic).toHaveBeenCalledWith({
      external_id: "ext",
      inbox_task_retrieve_offset: 20,
      include_streak_marks_earliest_date: "2026-01-01",
      include_streak_marks_latest_date: "2026-02-01",
    });
  });

  it("is not found when nothing is shared there", async () => {
    apiClient.habits.habitLoadPublic.mockRejectedValue(makeApiError(404));

    await expect(load()).rejects.toMatchObject({ status: 404 });
  });
});

describe("the published page of a habit, shown", () => {
  itIsAPublishedPage(page, {
    path: "/publish/ext",
    pattern: "/publish/:externalId",
    entityType: NamedEntityTag.HABIT,
    loaderData: {
      habit: aHabit("1", "Run"),
      tags: [],
      contacts: [],
      location: null,
      note: null,
      aspect: null,
      chapter: null,
      goal: null,
      stack: aHabitStack("3", "Mornings"),
      inboxTasks: [anInboxTask("40", { name: "Run on Tuesday" as never })],
      inboxTasksTotalCnt: 1,
      inboxTasksPageSize: 20,
      streakMarks: [],
      streakMarkEarliestDate: "2026-06-01",
      streakMarkLatestDate: "2026-06-15",
      streakInactivePeriods: [],
    },
    shows: "Run on Tuesday",
    notFound: "Could not find published habit ext!",
    error: "There was an error loading published habit ext! Please try again!",
  });
});
