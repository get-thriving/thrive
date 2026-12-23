// @vitest-environment node
import { describe, expect, it, vi } from "vitest";
import { RecurringTaskPeriod, WorkspaceFeature } from "@jupiter/webapi-client";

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
import { action, loader } from "#/core/apps/time_plans/routes/time-plans/$id";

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

    expect(await loader(loaderArgs(PATH, PARAMS))).toMatchObject({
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

    expect(await loader(loaderArgs(PATH, PARAMS))).toMatchObject({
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

    await expect(loader(loaderArgs(PATH, PARAMS))).rejects.toMatchObject({
      status: 404,
    });
  });
});

describe("the time plan page's action", () => {
  it("moves the plan and links it to the life plan, staying on it", async () => {
    expect(
      await expectPost(action, {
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
    await expectPost(action, {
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
    await expectPost(action, {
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
    await expectPost(action, {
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
      await expectPost(action, {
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
      expect(await expectPost(action, post)).toEqual({
        theType: "no-error-no-data",
      });
    },
  );

  it("shows what the WebAPI refused", async () => {
    apiClient.timePlans.timePlanChangeTimeConfig.mockRejectedValue(
      makeApiError(409, validationErrorBody("body", "There is a plan already")),
    );

    expect(
      await action(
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
