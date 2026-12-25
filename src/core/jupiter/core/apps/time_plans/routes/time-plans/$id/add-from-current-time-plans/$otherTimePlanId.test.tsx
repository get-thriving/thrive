import { screen, waitFor } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";
import {
  RecurringTaskPeriod,
  TimePlanActivityFeasability,
  TimePlanActivityKind,
  WorkspaceFeature,
} from "@jupiter/webapi-client";

import { makeApiError, validationErrorBody } from "#/core/testing/api-error";
import { apiClient } from "#/core/testing/fake-api-client";
import { actionArgs, loaderArgs } from "#/core/testing/route-args";
import { expectPost, withSummaries } from "#/core/testing/route-cases";
import { aChore, aChoreStack } from "#/core/apps/chores/testing/chore";
import { aHabitStack } from "#/core/apps/habits/testing/habit";
import { anActivity } from "#/core/apps/time_plans/testing/activity";
import {
  ACTIVITIES,
  DONENESS,
  TARGETS,
} from "#/core/apps/time_plans/testing/plan-world";
import { field } from "#/core/apps/time_plans/testing/task-picker-page";
import { aTimePlan } from "#/core/apps/time_plans/testing/time-plan";
import { anInboxTask } from "#/core/common/sub/inbox_tasks/testing/inbox-task";
import { anInDayBlock } from "#/core/common/sub/time_events/testing/in-day-entry";
import { renderRoute } from "#/core/testing/render";
import * as page from "#/core/apps/time_plans/routes/time-plans/$id/add-from-current-time-plans/$otherTimePlanId";

vi.mock(
  "#/core/infra/api-clients.server",
  () => import("#/core/testing/fake-api-clients-server"),
);

const PATH =
  "/app/workspace/apps/time-plans/tp/add-from-current-time-plans/other";
const PARAMS = { id: "tp", otherTimePlanId: "other" };
const PICK = {
  kind: TimePlanActivityKind.MAKE_PROGRESS,
  feasability: TimePlanActivityFeasability.STRETCH,
};

function withPlans(higher: boolean) {
  apiClient.timePlans.timePlanLoad.mockImplementation((async (args: {
    ref_id: string;
  }) => {
    switch (args.ref_id) {
      case "tp":
        return { time_plan: { ref_id: "tp" }, activities: [{ ref_id: "a" }] };
      case "other":
        return {
          time_plan: {
            ref_id: "other",
            right_now: "2026-06-08",
            period: RecurringTaskPeriod.WEEKLY,
          },
          activities: [{ ref_id: "oa" }],
          target_inbox_tasks: [{ ref_id: "i" }],
          target_big_plans: [],
          target_todo_tasks: [],
          target_habits: [],
          target_habit_stacks: [],
          target_chore_stacks: [],
          target_chores: [],
          activity_doneness: { oa: {} },
          higher_time_plan: higher ? { ref_id: "month" } : null,
          previous_time_plan: null,
        };
      case "month":
        return { sub_period_time_plans: [{ ref_id: "other" }] };
    }
    throw new Error(`No time plan ${args.ref_id}`);
  }) as never);
}

describe("the page that adds activities from another time plan", () => {
  it("loads both plans, the other's higher plan and its calendar", async () => {
    withSummaries();
    withPlans(true);
    apiClient.calendar.calendarLoadForDateAndPeriod.mockResolvedValue({
      entries: {
        todo_task_entries: [{ ref_id: "te" }],
        big_plan_entries: [{ ref_id: "be" }],
      },
    } as never);

    expect(await page.loader(loaderArgs(PATH, PARAMS))).toMatchObject({
      mainTimePlan: { ref_id: "tp" },
      mainActivities: [{ ref_id: "a" }],
      otherTimePlan: { ref_id: "other" },
      otherActivities: [{ ref_id: "oa" }],
      otherTargetInboxTasks: [{ ref_id: "i" }],
      otherTimeEventForInboxTasks: [{ ref_id: "te" }],
      otherTimeEventForBigPlans: [{ ref_id: "be" }],
      otherActivityTimeEventBlocks: [],
      otherHigherTimePlan: { ref_id: "month" },
      otherHigherTimePlanSubTimePlans: [{ ref_id: "other" }],
    });
    expect(
      apiClient.calendar.calendarLoadForDateAndPeriod,
    ).toHaveBeenCalledWith({
      right_now: "2026-06-08",
      period: RecurringTaskPeriod.WEEKLY,
    });
  });

  it("loads no calendar without the schedule, nor a higher plan when there is none", async () => {
    withSummaries([WorkspaceFeature.SCHEDULE]);
    withPlans(false);

    expect(await page.loader(loaderArgs(PATH, PARAMS))).toMatchObject({
      otherTimeEventForInboxTasks: [],
      otherTimeEventForBigPlans: [],
      otherHigherTimePlanSubTimePlans: undefined,
    });
    expect(
      apiClient.calendar.calendarLoadForDateAndPeriod,
    ).not.toHaveBeenCalled();
    expect(apiClient.timePlans.timePlanLoad).toHaveBeenCalledTimes(2);
  });

  it("is not found for a plan that is not there", async () => {
    withSummaries();
    apiClient.timePlans.timePlanLoad.mockRejectedValue(makeApiError(404));

    await expect(page.loader(loaderArgs(PATH, PARAMS))).rejects.toMatchObject({
      status: 404,
    });
  });

  it.each([
    ["add", false],
    ["add-and-override", true],
  ])("does %s, overriding the dates: %s", async (intent, override) => {
    await expectPost(page.action, {
      path: `${PATH}?time-plan%5Bview%5D=calendar`,
      params: PARAMS,
      form: { intent, targetActivitiesRefIds: "oa,ob", ...PICK },
      calls: "timePlans.timePlanAssociateWithActivities",
      with: {
        ref_id: "tp",
        other_time_plan_ref_id: "other",
        activity_ref_ids: ["oa", "ob"],
        ...PICK,
        override_existing_dates: override,
      },
      to: "/app/workspace/apps/time-plans/tp?time-plan%5Bview%5D=calendar",
    });
  });

  it("shows what the WebAPI refused", async () => {
    apiClient.timePlans.timePlanAssociateWithActivities.mockRejectedValue(
      makeApiError(422, validationErrorBody("activity_ref_ids", "Not there")),
    );

    expect(
      await page.action(
        actionArgs(
          PATH,
          { intent: "add", targetActivitiesRefIds: "", ...PICK },
          PARAMS,
        ),
      ),
    ).toMatchObject({ theType: "some-error-no-data" });
  });
});

const PATTERN =
  "/app/workspace/apps/time-plans/:id/add-from-current-time-plans/:otherTimePlanId";

// The other plan is plan-world's week, with Pack the boxes, a task of the
// big plan Move house, too. The plan it adds to has Write the report already.
const PACK = anInboxTask("60", {
  name: "Pack the boxes" as never,
  owner: "BigPlan:std:3" as never,
});
const PACKING = anActivity("25", "InboxTask:std:60", {
  time_plan_ref_id: "9",
  kind: TimePlanActivityKind.MAKE_PROGRESS,
});
// And the chore Dishes, the habit stack Morning and the chore stack Tidy up.
const ROUTINES = [
  anActivity("26", "Chore:std:7", { time_plan_ref_id: "9" }),
  anActivity("27", "HabitStack:std:8", { time_plan_ref_id: "9" }),
  anActivity("28", "ChoreStack:std:9", { time_plan_ref_id: "9" }),
];

function showPlans(
  options: {
    at?: string;
    main?: Partial<ReturnType<typeof aTimePlan>>;
    noTargets?: boolean;
    around?: boolean;
  } = {},
) {
  const around = options.around ?? true;
  return renderRoute(page, {
    path: options.at ?? `${PATH}?time-plan%5Bview%5D=calendar`,
    pattern: PATTERN,
    loaderData: {
      mainTimePlan: aTimePlan("tp", options.main),
      mainActivities: [anActivity("a", "TodoTask:std:4")],
      otherTimePlan: aTimePlan("9"),
      otherActivities: [...ACTIVITIES, PACKING, ...ROUTINES],
      otherTargetInboxTasks: [...TARGETS.inboxTasks, PACK],
      otherTargetBigPlans: options.noTargets ? null : TARGETS.bigPlans,
      otherTargetTodoTasks: options.noTargets ? null : TARGETS.todoTasks,
      otherTargetHabits: options.noTargets ? null : TARGETS.habits,
      otherTargetHabitStacks: options.noTargets
        ? null
        : [aHabitStack("8", "Morning")],
      otherTargetChoreStacks: options.noTargets
        ? null
        : [aChoreStack("9", "Tidy up")],
      otherTargetChores: options.noTargets ? null : [aChore("7", "Dishes")],
      otherActivityDoneness: DONENESS,
      otherTimeEventForInboxTasks: [
        { inbox_task: PACK, time_events: [anInDayBlock()] },
      ],
      otherTimeEventForBigPlans: [
        { big_plan: TARGETS.bigPlans[0], time_events: [] },
      ],
      otherActivityTimeEventBlocks: [
        anInDayBlock({ owner: "TimePlanActivity:std:22" as never }),
        anInDayBlock({
          ref_id: "22" as never,
          owner: "TimePlanActivity:std:22" as never,
        }),
      ],
      otherHigherTimePlan: around
        ? aTimePlan("m", {
            name: "Monthly plan for June" as never,
            period: RecurringTaskPeriod.MONTHLY,
          })
        : null,
      otherPreviousTimePlan: around
        ? aTimePlan("w24", { name: "Weekly plan for 2026 W24" as never })
        : null,
      otherHigherTimePlanSubTimePlans: around
        ? [aTimePlan("w26", { name: "Weekly plan for 2026 W26" as never })]
        : undefined,
    },
  });
}

describe("the page", () => {
  it("lists the other plan's activities that are not done nor here already", async () => {
    showPlans();

    expect(await screen.findByText("Run")).toBeTruthy();
    expect(screen.getByText("Move house")).toBeTruthy();
    expect(screen.getByText("Pack the boxes")).toBeTruthy();
    expect(screen.getByText("Dishes")).toBeTruthy();
    expect(screen.getByText("Morning")).toBeTruthy();
    expect(screen.getByText("Tidy up")).toBeTruthy();
    expect(screen.queryByText("Write the report")).toBeNull();
    expect(screen.queryByText("Run on Tuesday")).toBeNull();
  });

  it("shows the plans around the other one", async () => {
    showPlans();

    expect(await screen.findByText("Higher Time Plan")).toBeTruthy();
    expect(screen.getByText("Monthly plan for June")).toBeTruthy();
    expect(screen.getByText("Previous Time Plan")).toBeTruthy();
    expect(screen.getByText("Weekly plan for 2026 W24")).toBeTruthy();
    expect(screen.getByText("Sub Time Plans")).toBeTruthy();
    expect(screen.getByText("Weekly plan for 2026 W26")).toBeTruthy();
  });

  it("shows none around it when there are none", async () => {
    showPlans({ around: false, noTargets: true });

    expect(await screen.findByText("Pack the boxes")).toBeTruthy();
    expect(screen.queryByText("Higher Time Plan")).toBeNull();
    expect(screen.queryByText("Previous Time Plan")).toBeNull();
    expect(screen.queryByText("Sub Time Plans")).toBeNull();
  });

  it("leaves out tasks for a plan longer than a week", async () => {
    showPlans({ main: { period: RecurringTaskPeriod.MONTHLY } });

    expect(await screen.findByText("Run")).toBeTruthy();
    expect(screen.queryByText("Pack the boxes")).toBeNull();
  });

  it.each([
    ["kind", "make-progress", ["Pack the boxes"], ["Run"]],
    ["feasability", "stretch", ["Move house"], ["Run", "Pack the boxes"]],
  ])("keeps the activities of one %s", async (filter, value, shown, hidden) => {
    showPlans({
      at: `${PATH}?time-plan-add-from-current-time-plans%5B${filter}%5D=${value}`,
    });

    for (const name of shown) {
      expect(await screen.findByText(name)).toBeTruthy();
    }
    for (const name of hidden) {
      expect(screen.queryByText(name)).toBeNull();
    }
  });

  it("filters by kind and feasability, when asked", async () => {
    const { user } = showPlans();

    await user.click(await screen.findByRole("combobox", { name: "Kind" }));
    await user.click(screen.getByRole("option", { name: "Make Progress" }));
    expect(await screen.findByText("Pack the boxes")).toBeTruthy();
    await waitFor(() => expect(screen.queryByText("Run")).toBeNull());

    await user.click(screen.getByRole("combobox", { name: "Feasability" }));
    await user.click(screen.getByRole("option", { name: "Stretch" }));
    await waitFor(() =>
      expect(screen.queryByText("Pack the boxes")).toBeNull(),
    );
  });

  it("picks the activities to add, and unpicks them", async () => {
    const { user } = showPlans();

    await user.click(await screen.findByText("Run"));
    await user.click(screen.getByText("Move house"));
    expect(field("targetActivitiesRefIds")).toHaveValue("22,24");
    await user.click(screen.getByText("Run"));
    expect(field("targetActivitiesRefIds")).toHaveValue("24");
  });

  it("adds them as nice to haves to finish, and goes back to the plan", async () => {
    showPlans();

    expect(await screen.findByRole("button", { name: "Add" })).toBeEnabled();
    expect(
      screen.getByRole("button", { name: "Add And Override Dates" }),
    ).toBeEnabled();
    expect(field("kind")).toHaveValue(TimePlanActivityKind.FINISH);
    expect(field("feasability")).toHaveValue(
      TimePlanActivityFeasability.NICE_TO_HAVE,
    );
    expect(
      screen.getByRole("link", { name: "Close" }).getAttribute("href"),
    ).toBe("/app/workspace/apps/time-plans/tp?time-plan%5Bview%5D=calendar");
  });

  it("sorts by the kind and feasability picked", async () => {
    const { user } = showPlans();

    await user.click(
      await screen.findByRole("button", { name: "Make Progress" }),
    );
    await user.click(screen.getByRole("button", { name: "Stretch" }));

    expect(field("kind")).toHaveValue(TimePlanActivityKind.MAKE_PROGRESS);
    expect(field("feasability")).toHaveValue(
      TimePlanActivityFeasability.STRETCH,
    );
  });

  it("changes nothing in an archived plan", async () => {
    showPlans({ main: { archived: true } });

    expect(await screen.findByRole("button", { name: "Add" })).toBeDisabled();
  });

  it.each([
    [404, "Could not find time plan other to add to time plan tp!"],
    [
      500,
      "There was an error loading time plan other to add to time plan tp! Please try again!",
    ],
  ])("says so when a plan fails with %i", async (status, message) => {
    renderRoute(page, {
      path: PATH,
      pattern: PATTERN,
      loader: () => {
        throw new Response("", { status });
      },
    });

    expect(await screen.findByText(message)).toBeTruthy();
  });
});
