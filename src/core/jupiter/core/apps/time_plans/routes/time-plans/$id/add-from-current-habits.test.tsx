import { screen, waitFor } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";
import {
  RecurringTaskPeriod,
  TimePlanActivityFeasability,
  TimePlanActivityKind,
} from "@jupiter/webapi-client";

import { makeApiError, validationErrorBody } from "#/core/testing/api-error";
import { apiClient } from "#/core/testing/fake-api-client";
import { actionArgs, loaderArgs } from "#/core/testing/route-args";
import { expectPost, locationOf } from "#/core/testing/route-cases";
import {
  aHabit as someHabit,
  aHabitStack as someHabitStack,
} from "#/core/apps/habits/testing/habit";
import { anAspect } from "#/core/apps/life_plan/testing/life-plan";
import { anActivity } from "#/core/apps/time_plans/testing/activity";
import { field } from "#/core/apps/time_plans/testing/task-picker-page";
import { aTimePlan } from "#/core/apps/time_plans/testing/time-plan";
import { anInboxTask } from "#/core/common/sub/inbox_tasks/testing/inbox-task";
import { renderRoute } from "#/core/testing/render";
import * as page from "#/core/apps/time_plans/routes/time-plans/$id/add-from-current-habits";

vi.mock(
  "#/core/infra/api-clients.server",
  () => import("#/core/testing/fake-api-clients-server"),
);

const PARAMS = { id: "tp" };
const PICK = {
  kind: TimePlanActivityKind.FINISH,
  feasability: TimePlanActivityFeasability.MUST_DO,
};

function withTimePlan(period = RecurringTaskPeriod.WEEKLY, extra = {}) {
  apiClient.timePlans.timePlanLoad.mockResolvedValue({
    time_plan: { ref_id: "tp", period },
    activities: [{ ref_id: "a" }],
    ...extra,
  } as never);
}

const PATH =
  "/app/workspace/apps/time-plans/tp/add-from-current-habits?time-plan%5Bview%5D=calendar";

function aHabit(refId: string, period: RecurringTaskPeriod, hasOld = false) {
  return {
    habit: { ref_id: refId, gen_params: { period } },
    has_uncompleted_historical_inbox_tasks: hasOld,
  };
}

describe("adding the current habits to a time plan", () => {
  it("loads the tasks of the habits that make them for longer than the plan, or have old ones", async () => {
    withTimePlan(RecurringTaskPeriod.WEEKLY);
    apiClient.habits.habitFindSuitableForTimePlan.mockResolvedValue({
      entries: [
        aHabit("monthly", RecurringTaskPeriod.MONTHLY),
        aHabit("daily", RecurringTaskPeriod.DAILY),
        aHabit("old", RecurringTaskPeriod.DAILY, true),
      ],
    } as never);
    apiClient.habits.habitStackFindSuitableForTimePlan.mockResolvedValue({
      entries: [
        {
          habit_stack: { ref_id: "s", period: RecurringTaskPeriod.QUARTERLY },
          habits: [{ ref_id: "in-stack" }, { ref_id: "monthly" }],
          has_uncompleted_historical_inbox_tasks: false,
        },
        {
          habit_stack: { ref_id: "s2", period: RecurringTaskPeriod.DAILY },
          habits: [{ ref_id: "skipped" }],
          has_uncompleted_historical_inbox_tasks: false,
        },
      ],
    } as never);
    apiClient.inboxTasks.inboxTaskFind.mockResolvedValue({
      entries: [{ inbox_task: { ref_id: "i" } }],
    } as never);

    expect(await page.loader(loaderArgs(PATH, PARAMS))).toMatchObject({
      inboxTasks: [{ ref_id: "i" }],
    });
    expect(apiClient.inboxTasks.inboxTaskFind).toHaveBeenCalledWith(
      expect.objectContaining({
        filter_namespace: ["Habit:std"],
        filter_source_entity_ref_ids: ["monthly", "old", "in-stack"],
      }),
    );
  });

  it("looks for no tasks when no habit would have them", async () => {
    withTimePlan(RecurringTaskPeriod.WEEKLY);
    apiClient.habits.habitFindSuitableForTimePlan.mockResolvedValue({
      entries: [aHabit("daily", RecurringTaskPeriod.DAILY)],
    } as never);
    apiClient.habits.habitStackFindSuitableForTimePlan.mockResolvedValue({
      entries: [],
    } as never);

    expect(await page.loader(loaderArgs(PATH, PARAMS))).toMatchObject({
      inboxTasks: [],
    });
    expect(apiClient.inboxTasks.inboxTaskFind).not.toHaveBeenCalled();
  });

  it("is only for daily and weekly plans", async () => {
    withTimePlan(RecurringTaskPeriod.YEARLY);

    await expect(page.loader(loaderArgs(PATH, PARAMS))).rejects.toMatchObject({
      status: 400,
    });
  });

  it("adds the habits and the stacks picked, and goes back to the plan", async () => {
    apiClient.timePlans.timePlanAssociateWithHabitStacks.mockResolvedValue(
      {} as never,
    );

    await expectPost(page.action, {
      path: PATH,
      params: PARAMS,
      form: {
        intent: "add",
        targetHabitRefIds: "x,y",
        targetHabitStackRefIds: "s",
        ...PICK,
      },
      calls: "timePlans.timePlanAssociateWithHabits",
      with: { ref_id: "tp", habit_ref_ids: ["x", "y"], ...PICK },
      to: "/app/workspace/apps/time-plans/tp?time-plan%5Bview%5D=calendar",
    });
    expect(
      apiClient.timePlans.timePlanAssociateWithHabitStacks,
    ).toHaveBeenCalledWith({
      ref_id: "tp",
      habit_stack_ref_ids: ["s"],
      ...PICK,
    });
  });

  it("adds nothing when nothing is picked", async () => {
    const result = await page.action(
      actionArgs(
        PATH,
        {
          intent: "add",
          targetHabitRefIds: "",
          targetHabitStackRefIds: "",
          ...PICK,
        },
        PARAMS,
      ),
    );

    expect(locationOf(result)).toBe(
      "/app/workspace/apps/time-plans/tp?time-plan%5Bview%5D=calendar",
    );
    expect(
      apiClient.timePlans.timePlanAssociateWithHabits,
    ).not.toHaveBeenCalled();
    expect(
      apiClient.timePlans.timePlanAssociateWithHabitStacks,
    ).not.toHaveBeenCalled();
  });

  it("shows what the WebAPI refused", async () => {
    apiClient.timePlans.timePlanAssociateWithHabits.mockRejectedValue(
      makeApiError(422, validationErrorBody("ref_id", "Not allowed")),
    );

    expect(
      await page.action(
        actionArgs(
          PATH,
          {
            intent: "add",
            targetHabitRefIds: "x",
            targetHabitStackRefIds: "",
            ...PICK,
          },
          PARAMS,
        ),
      ),
    ).toMatchObject({
      theType: "some-error-no-data",
    });
  });
});

const HEALTH = anAspect("2", "Health", "1");

function anEntry(
  habit: ReturnType<typeof someHabit>,
  generates: boolean,
  hasOld = false,
) {
  return {
    habit,
    aspect: HEALTH,
    would_generate_in_time_plan: generates,
    has_uncompleted_historical_inbox_tasks: hasOld,
  };
}

function aStackEntry(
  habitStack: ReturnType<typeof someHabitStack>,
  generates: boolean,
  members: Array<ReturnType<typeof someHabit>> = [],
) {
  return {
    habit_stack: habitStack,
    habits: members,
    aspect: members.length > 0 ? HEALTH : null,
    would_generate_in_time_plan: generates,
    has_uncompleted_historical_inbox_tasks: false,
  };
}

const MONTHLY = {
  period: RecurringTaskPeriod.MONTHLY,
  eisen: "regular",
  difficulty: "easy",
} as never;

// A weekly plan, with the habit Walk and the stack Lunch in it already.
// Run makes tasks this week, Swim each month, with one of June's done, and
// Read too, but none this week. The stack Morning makes tasks this week, and
// Evening, of Read, each month.
const RUN = someHabit("1", "Run");
const SWIM = someHabit("2", "Swim", { gen_params: MONTHLY });
const READ = someHabit("3", "Read", { gen_params: MONTHLY });
const HABITS = [
  anEntry(RUN, true),
  anEntry(SWIM, false, true),
  anEntry(READ, false),
  anEntry(someHabit("4", "Walk"), true),
  anEntry(someHabit("5", "Old", { archived: true }), true),
  anEntry(someHabit("6", "Paused", { suspended: true }), true),
  anEntry(someHabit("7", "Yoga", { stack_ref_id: "11" as never }), true),
];
const STACKS = [
  aStackEntry(
    someHabitStack("11", "Morning", RecurringTaskPeriod.WEEKLY),
    true,
  ),
  aStackEntry(
    someHabitStack("12", "Evening", RecurringTaskPeriod.MONTHLY),
    false,
    [READ],
  ),
  aStackEntry(someHabitStack("13", "Lunch", RecurringTaskPeriod.WEEKLY), true),
  aStackEntry(
    someHabitStack("14", "Gone", RecurringTaskPeriod.WEEKLY, {
      archived: true,
    }),
    true,
  ),
];

function show(
  options: {
    habits?: typeof HABITS;
    stacks?: typeof STACKS;
    archived?: boolean;
    phone?: boolean;
  } = {},
) {
  return renderRoute(page, {
    path: PATH,
    pattern: "/app/workspace/apps/time-plans/:id/add-from-current-habits",
    phone: options.phone,
    loaderData: {
      timePlan: aTimePlan("tp", { archived: options.archived ?? false }),
      activities: [
        anActivity("a", "Habit:std:4"),
        anActivity("b", "HabitStack:std:13"),
      ],
      habits: options.habits ?? HABITS,
      habitStacks: options.stacks ?? STACKS,
      inboxTasks: [
        anInboxTask("20", {
          owner: "Habit:std:2" as never,
          recurring_timeline: "2026,Q2,Jun" as never,
          status: "done" as never,
        }),
        anInboxTask("21", { owner: "TodoTask:std:9" as never }),
      ],
    },
  });
}

describe("the page", () => {
  it("lists what makes tasks in the plan, by period", async () => {
    show();

    expect(await screen.findByText("Run")).toBeTruthy();
    expect(screen.getByText("Swim")).toBeTruthy();
    expect(screen.getByText("Morning")).toBeTruthy();
    expect(screen.getByText("Weekly")).toBeTruthy();
    expect(screen.getByText("Monthly")).toBeTruthy();
    expect(screen.getAllByText("⭐ Health")).not.toHaveLength(0);
    for (const name of [
      "Read",
      "Evening",
      "Walk",
      "Lunch",
      "Old",
      "Paused",
      "Gone",
      "Yoga",
    ]) {
      expect(screen.queryByText(name)).toBeNull();
    }
  });

  it("shows how far a habit of a longer period is", async () => {
    show();

    expect(await screen.findByText("(1 done / 1 generated)")).toBeTruthy();
  });

  it("shows all of them, when asked", async () => {
    const { user } = show();

    await user.click(await screen.findByRole("combobox", { name: "Show" }));
    await user.click(screen.getByRole("option", { name: "All" }));

    expect(await screen.findByText("Read")).toBeTruthy();
    expect(screen.getByText("Evening")).toBeTruthy();
    expect(screen.getAllByText("(0 done / 0 generated)")).not.toHaveLength(0);
  });

  it("says when none make tasks in the plan", async () => {
    show({ habits: [anEntry(READ, false)], stacks: [] });

    expect(
      await screen.findByText(
        "No habits or stacks would generate tasks in this period. Switch to All to see them.",
      ),
    ).toBeTruthy();
  });

  it("picks the habits and stacks to add, and unpicks them", async () => {
    const { user } = show();

    await user.click(await screen.findByText("Run"));
    await user.click(screen.getByText("Morning"));
    expect(field("targetHabitRefIds")).toHaveValue("1");
    expect(field("targetHabitStackRefIds")).toHaveValue("11");

    await user.click(screen.getByText("Run"));
    await user.click(screen.getByText("Morning"));
    expect(field("targetHabitRefIds")).toHaveValue("");
    expect(field("targetHabitStackRefIds")).toHaveValue("");
  });

  it("keeps what is picked in sight when it is no longer in the period", async () => {
    const { user } = show();

    await user.click(await screen.findByRole("combobox", { name: "Show" }));
    await user.click(screen.getByRole("option", { name: "All" }));
    await user.click(await screen.findByText("Read"));
    await user.click(screen.getByText("Evening"));
    await user.click(screen.getByRole("combobox", { name: "Show" }));
    await user.click(screen.getByRole("option", { name: "In Period" }));

    await waitFor(() => expect(screen.getByText("Read")).toBeTruthy());
    expect(screen.getByText("Evening")).toBeTruthy();
  });

  it("adds them as nice to haves to finish, and goes back to the plan", async () => {
    show();

    expect(await screen.findByRole("button", { name: "Add" })).toBeEnabled();
    expect(field("kind")).toHaveValue(TimePlanActivityKind.FINISH);
    expect(field("feasability")).toHaveValue(
      TimePlanActivityFeasability.NICE_TO_HAVE,
    );
    expect(
      screen.getByRole("link", { name: "Close" }).getAttribute("href"),
    ).toBe("/app/workspace/apps/time-plans/tp?time-plan%5Bview%5D=calendar");
  });

  it("changes nothing in an archived plan", async () => {
    show({ archived: true });

    expect(await screen.findByRole("button", { name: "Add" })).toBeDisabled();
  });

  it("names the periods short on a phone", async () => {
    show({ phone: true });

    expect(await screen.findByText("Wk")).toBeTruthy();
  });

  it.each([
    [404, "Could not find time plan #tp!"],
    [500, "There was an error loading time plan #tp! Please try again!"],
  ])("says so when the plan fails with %i", async (status, message) => {
    renderRoute(page, {
      path: PATH,
      pattern: "/app/workspace/apps/time-plans/:id/add-from-current-habits",
      loader: () => {
        throw new Response("", { status });
      },
    });

    expect(await screen.findByText(message)).toBeTruthy();
  });
});
