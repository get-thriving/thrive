// @vitest-environment node
import { describe, expect, it, vi } from "vitest";
import {
  Difficulty,
  Eisen,
  HabitRepeatsStrategy,
  WorkspaceFeature,
} from "@jupiter/webapi-client";

import { apiClient } from "#/core/testing/fake-api-client";
import { loaderArgs } from "#/core/testing/route-args";
import {
  expectPost,
  noTagsOrContacts,
  publishPosts,
  withSummaries,
} from "#/core/testing/route-cases";
import { action, loader } from "#/core/apps/habits/routes/habits/habits/$id";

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

    const data = await loader(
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

    await loader(loaderArgs(PATH, PARAMS));
    await loader(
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

    const data = await loader(loaderArgs(PATH, PARAMS));

    expect(data?.allStacks).toEqual([
      { ref_id: "s1" },
      { ref_id: "s2", archived: true },
    ]);
    expect(data?.timePlanActivities).toBeUndefined();
  });

  it("does not offer the stack twice", async () => {
    withHabit([WorkspaceFeature.TIME_PLANS], { ref_id: "s1" });

    expect((await loader(loaderArgs(PATH, PARAMS)))?.allStacks).toEqual([
      { ref_id: "s1" },
    ]);
  });
});

describe("the habit page's action", () => {
  it("saves the habit, the blanks left unset", async () => {
    await expectPost(action, {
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
    await expectPost(action, {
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
    await expectPost(action, {
      path: PATH,
      params: PARAMS,
      form: { intent },
      calls: `habits.${method}`,
      with: { ref_id: "1" },
      to,
    });
  });

  it("adds a note", async () => {
    await expectPost(action, {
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
      expect(await expectPost(action, post)).toEqual({
        theType: "no-error-no-data",
      });
    },
  );
});
