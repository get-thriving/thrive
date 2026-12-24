import { screen, waitFor } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";
import {
  Difficulty,
  Eisen,
  RecurringTaskPeriod,
  Schedulability,
  TimePlanGenerationApproach,
  WorkspaceFeature,
} from "@jupiter/webapi-client";

import { makeApiError, validationErrorBody } from "#/core/testing/api-error";
import { apiClient } from "#/core/testing/fake-api-client";
import { actionArgs, loaderArgs } from "#/core/testing/route-args";
import { expectPost } from "#/core/testing/route-cases";
import * as page from "#/core/apps/time_plans/routes/time-plans/settings";
import { anInboxTask } from "#/core/common/sub/inbox_tasks/testing/inbox-task";
import { renderRoute } from "#/core/testing/render";
import { aWorkspace } from "#/core/workspaces/testing/workspace";

vi.mock(
  "#/core/infra/api-clients.server",
  () => import("#/core/testing/fake-api-clients-server"),
);

const PATH = "/app/workspace/apps/time-plans/settings";

describe("the time plan settings' loader", () => {
  it("loads how time plans are made", async () => {
    apiClient.timePlans.timePlanLoadSettings.mockResolvedValue({
      periods: [RecurringTaskPeriod.WEEKLY],
      generation_approach: TimePlanGenerationApproach.ONLY_PLAN,
      generation_in_advance_days: {},
      planning_task_gen_params: null,
      planning_task_scheduling_params: null,
      include_aspects_in_note: true,
      include_goals_in_note: false,
      planning_tasks: [],
    } as never);

    expect(await page.loader(loaderArgs(PATH))).toEqual({
      periods: [RecurringTaskPeriod.WEEKLY],
      generationApproach: TimePlanGenerationApproach.ONLY_PLAN,
      generationInAdvanceDays: {},
      planningTaskGenParams: null,
      planningTaskSchedulingParams: null,
      includeAspectsInNote: true,
      includeGoalsInNote: false,
      planningTasks: [],
    });
  });
});

describe("the time plan settings' action", () => {
  it("saves the settings, with only the days given", async () => {
    await expectPost(page.action, {
      path: PATH,
      form: {
        intent: "update",
        periods: `${RecurringTaskPeriod.DAILY},${RecurringTaskPeriod.WEEKLY}`,
        generationApproach: TimePlanGenerationApproach.BOTH_PLAN_AND_TASK,
        generationInAdvanceDaysForDaily: "1",
        generationInAdvanceDaysForWeekly: "2",
        generationInAdvanceDaysForMonthly: "3",
        generationInAdvanceDaysForQuarterly: "4",
        generationInAdvanceDaysForYearly: "5",
        planningTaskEisen: Eisen.IMPORTANT,
        planningTaskDifficulty: Difficulty.EASY,
        includeGoalsInNote: "on",
      },
      calls: "timePlans.timePlanUpdateSettings",
      with: {
        periods: {
          should_change: true,
          value: [RecurringTaskPeriod.DAILY, RecurringTaskPeriod.WEEKLY],
        },
        generation_approach: {
          should_change: true,
          value: TimePlanGenerationApproach.BOTH_PLAN_AND_TASK,
        },
        generation_in_advance_days: {
          should_change: true,
          value: {
            [RecurringTaskPeriod.DAILY]: 1,
            [RecurringTaskPeriod.WEEKLY]: 2,
            [RecurringTaskPeriod.MONTHLY]: 3,
            [RecurringTaskPeriod.QUARTERLY]: 4,
            [RecurringTaskPeriod.YEARLY]: 5,
          },
        },
        planning_task_eisen: { should_change: true, value: Eisen.IMPORTANT },
        planning_task_difficulty: {
          should_change: true,
          value: Difficulty.EASY,
        },
        include_aspects_in_note: { should_change: true, value: false },
        include_goals_in_note: { should_change: true, value: true },
        schedulability: { should_change: false },
        scheduling_event_duration_mins: { should_change: false },
        scheduling_event_count: { should_change: false },
      },
      to: PATH,
    });
  });

  it("saves how the planning tasks are scheduled", async () => {
    await expectPost(page.action, {
      path: PATH,
      form: {
        intent: "update",
        periods: RecurringTaskPeriod.WEEKLY,
        generationApproach: TimePlanGenerationApproach.NONE,
        schedulability: Schedulability.NOT_SCHEDULABLE,
      },
      calls: "timePlans.timePlanUpdateSettings",
      with: expect.objectContaining({
        generation_in_advance_days: { should_change: true, value: {} },
        schedulability: {
          should_change: true,
          value: Schedulability.NOT_SCHEDULABLE,
        },
      }),
      to: PATH,
    });
  });

  it("makes the planning tasks again", async () => {
    await expectPost(page.action, {
      path: PATH,
      form: { intent: "regen" },
      calls: "timePlans.timePlanRegen",
      with: {},
      to: PATH,
    });
  });

  it("shows what the WebAPI refused", async () => {
    apiClient.timePlans.timePlanRegen.mockRejectedValue(
      makeApiError(422, validationErrorBody("periods", "None")),
    );

    expect(
      await page.action(actionArgs(PATH, { intent: "regen" })),
    ).toMatchObject({
      theType: "some-error-no-data",
    });
  });
});

function field(name: string): HTMLInputElement {
  return document.querySelector(`input[name="${name}"]`) as HTMLInputElement;
}

async function approach(id: string): Promise<HTMLElement> {
  await screen.findByRole("button", { name: "Save" });
  return document.getElementById(id) as HTMLElement;
}

// Plans of a week and a month, the week's made three days ahead.
const LOADED = {
  periods: [RecurringTaskPeriod.WEEKLY, RecurringTaskPeriod.MONTHLY],
  generationApproach: TimePlanGenerationApproach.ONLY_PLAN,
  generationInAdvanceDays: { [RecurringTaskPeriod.WEEKLY]: 3 },
  planningTaskGenParams: null,
  planningTaskSchedulingParams: null,
  includeAspectsInNote: true,
  includeGoalsInNote: false,
  planningTasks: [anInboxTask("1", { name: "Plan the week" } as never)],
};

function show(
  options: {
    loaded?: object;
    without?: WorkspaceFeature[];
    phone?: boolean;
  } = {},
) {
  return renderRoute(page, {
    path: PATH,
    phone: options.phone,
    loaderData: { ...LOADED, ...options.loaded },
    topLevelInfo:
      options.without === undefined
        ? {}
        : { workspace: aWorkspace(options.without) },
  });
}

describe("the page", () => {
  it("shows how plans are made, and how many days ahead", async () => {
    show();

    expect(await screen.findByRole("button", { name: "Save" })).toBeTruthy();
    expect(field("generationInAdvanceDaysForWeekly")).toHaveValue("3");
    expect(field("generationInAdvanceDaysForMonthly")).toHaveValue("1");
    expect(field("generationInAdvanceDaysForDaily")).toBeNull();
    expect(field("includeAspectsInNote")).toBeChecked();
    expect(field("includeGoalsInNote")).not.toBeChecked();
    expect(screen.queryByText("Planning Task Eisen")).toBeNull();
    expect(screen.getByText("Plan the week")).toBeTruthy();
  });

  it("asks of the planning tasks when they are made too", async () => {
    const { user } = show();

    await user.click(await approach("approach-both"));
    expect(await screen.findByText("Planning Task Eisen")).toBeTruthy();
    expect(field("planningTaskEisen")).toHaveValue(Eisen.IMPORTANT);
    expect(field("planningTaskDifficulty")).toHaveValue(Difficulty.EASY);
  });

  it("starts the planning tasks from how they are made now", async () => {
    show({
      loaded: {
        generationApproach: TimePlanGenerationApproach.BOTH_PLAN_AND_TASK,
        planningTaskGenParams: {
          eisen: Eisen.URGENT,
          difficulty: Difficulty.HARD,
        },
      },
    });

    expect(await screen.findByText("Planning Task Eisen")).toBeTruthy();
    expect(field("planningTaskEisen")).toHaveValue(Eisen.URGENT);
    expect(field("planningTaskDifficulty")).toHaveValue(Difficulty.HARD);
  });

  it("asks for no days ahead when nothing is made", async () => {
    const { user } = show();

    await user.click(await approach("approach-none"));
    await waitFor(() =>
      expect(field("generationInAdvanceDaysForWeekly")).toBeNull(),
    );
  });

  it("asks for the days ahead of a period once it is planned", async () => {
    const { user } = show();

    await user.click(await screen.findByRole("button", { name: "Daily" }));
    expect(field("generationInAdvanceDaysForDaily")).toHaveValue("1");
  });

  it("stacks the fields on a phone", async () => {
    show({
      phone: true,
      loaded: {
        generationApproach: TimePlanGenerationApproach.BOTH_PLAN_AND_TASK,
      },
    });

    expect(await screen.findByText("Planning Task Eisen")).toBeTruthy();
    expect(field("generationInAdvanceDaysForWeekly")).toHaveValue("3");
  });

  it("asks nothing of the note without the life plan", async () => {
    show({ without: [WorkspaceFeature.LIFE_PLAN] });

    expect(await screen.findByRole("button", { name: "Save" })).toBeTruthy();
    expect(field("includeAspectsInNote")).toBeNull();
  });

  it("shows nothing without time plans", async () => {
    show({ without: [WorkspaceFeature.TIME_PLANS] });

    await screen.findByRole("link", { name: "Close" });
    expect(screen.queryByRole("button", { name: "Save" })).toBeNull();
  });

  it("says so when the settings are not there", async () => {
    renderRoute(page, {
      path: PATH,
      loader: () => {
        throw new Response("", { status: 404 });
      },
    });

    expect(
      await screen.findByText("Could not find the time plans settings!"),
    ).toBeTruthy();
  });

  it("says so when the settings fail to load", async () => {
    renderRoute(page, {
      path: PATH,
      loader: () => {
        throw new Response("", { status: 500 });
      },
    });

    expect(
      await screen.findByText(
        "There was an error loading the time plans settings! Please try again!",
      ),
    ).toBeTruthy();
  });
});
