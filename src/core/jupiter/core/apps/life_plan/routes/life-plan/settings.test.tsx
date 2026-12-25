import { screen, waitFor } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";
import {
  Difficulty,
  Eisen,
  LifePlanEvalApproach,
  RecurringTaskPeriod,
  Schedulability,
  WorkspaceFeature,
} from "@jupiter/webapi-client";

import { makeApiError, validationErrorBody } from "#/core/testing/api-error";
import { apiClient } from "#/core/testing/fake-api-client";
import { actionArgs, loaderArgs } from "#/core/testing/route-args";
import { renderRoute } from "#/core/testing/render";
import { itExplainsLoadErrors, recordPosts } from "#/core/testing/route-page";
import { expectPost, withSummaries } from "#/core/testing/route-cases";
import { aLifePlan } from "#/core/apps/life_plan/testing/life-plan";
import { anInboxTask } from "#/core/common/sub/inbox_tasks/testing/inbox-task";
import { aWorkspace } from "#/core/workspaces/testing/workspace";
import * as page from "#/core/apps/life_plan/routes/life-plan/settings";

vi.mock(
  "#/core/infra/api-clients.server",
  () => import("#/core/testing/fake-api-clients-server"),
);

const PATH = "/app/workspace/apps/life-plan/settings";

describe("the life plan settings' loader", () => {
  it("loads the life plan and how it is evaluated", async () => {
    withSummaries([], { life_plan: { ref_id: "lp" } });
    apiClient.lifePlan.lifePlanLoadEvalSettings.mockResolvedValue({
      eval_periods: [RecurringTaskPeriod.YEARLY],
      eval_approach: LifePlanEvalApproach.NONE,
      eval_task_gen_params: null,
      eval_task_scheduling_params: null,
      eval_task_generation_in_advance_days: {},
      eval_tasks: [],
    } as never);

    expect(await page.loader(loaderArgs(PATH))).toEqual({
      lifePlan: { ref_id: "lp" },
      evalPeriods: [RecurringTaskPeriod.YEARLY],
      evalApproach: LifePlanEvalApproach.NONE,
      evalTaskGenParams: null,
      evalTaskSchedulingParams: null,
      evalTaskGenerationInAdvanceDays: {},
      evalTasks: [],
    });
  });
});

describe("the life plan settings' action", () => {
  it("saves the birthday and the year of birth", async () => {
    await expectPost(page.action, {
      path: PATH,
      form: { intent: "update", birthday: "12 Mar", birthYear: "1990" },
      calls: "lifePlan.lifePlanUpdate",
      with: {
        birthday: { should_change: true, value: "12 Mar" },
        birth_year: { should_change: true, value: 1990 },
      },
      to: PATH,
    });
  });

  it("saves how the life plan is evaluated, with only the days given", async () => {
    await expectPost(page.action, {
      path: PATH,
      form: {
        intent: "update-eval-settings",
        evalPeriods: `${RecurringTaskPeriod.MONTHLY},${RecurringTaskPeriod.YEARLY}`,
        evalApproach: LifePlanEvalApproach.TASK,
        evalTaskGenerationInAdvanceDaysForMonthly: "3",
        evalTaskGenerationInAdvanceDaysForYearly: "14",
        evalTaskEisen: Eisen.IMPORTANT,
        evalTaskDifficulty: Difficulty.HARD,
        schedulability: Schedulability.NOT_SCHEDULABLE,
      },
      calls: "lifePlan.lifePlanUpdateEvalSettings",
      with: {
        eval_periods: {
          should_change: true,
          value: [RecurringTaskPeriod.MONTHLY, RecurringTaskPeriod.YEARLY],
        },
        eval_approach: {
          should_change: true,
          value: LifePlanEvalApproach.TASK,
        },
        eval_task_eisen: { should_change: true, value: Eisen.IMPORTANT },
        eval_task_difficulty: { should_change: true, value: Difficulty.HARD },
        eval_task_generation_in_advance_days: {
          should_change: true,
          value: {
            [RecurringTaskPeriod.MONTHLY]: 3,
            [RecurringTaskPeriod.YEARLY]: 14,
          },
        },
        schedulability: {
          should_change: true,
          value: Schedulability.NOT_SCHEDULABLE,
        },
        scheduling_event_duration_mins: { should_change: true, value: null },
        scheduling_event_count: { should_change: true, value: null },
      },
      to: PATH,
    });
  });

  it("makes the evaluation tasks again", async () => {
    await expectPost(page.action, {
      path: PATH,
      form: { intent: "regen" },
      calls: "lifePlan.lifePlanRegen",
      with: {},
      to: PATH,
    });
  });

  it("shows what the WebAPI refused", async () => {
    apiClient.lifePlan.lifePlanUpdate.mockRejectedValue(
      makeApiError(422, validationErrorBody("birthday", "Not a day")),
    );

    expect(
      await page.action(
        actionArgs(PATH, {
          intent: "update",
          birthday: "x",
          birthYear: "1990",
        }),
      ),
    ).toMatchObject({ theType: "some-error-no-data" });
  });
});

function field(name: string): HTMLInputElement {
  return document.querySelector(`input[name="${name}"]`) as HTMLInputElement;
}

// Evaluated each year, eleven days ahead, by an eval task.
const LOADED = {
  lifePlan: aLifePlan(),
  evalPeriods: [RecurringTaskPeriod.YEARLY, RecurringTaskPeriod.WEEKLY],
  evalApproach: LifePlanEvalApproach.TASK,
  evalTaskGenParams: null,
  evalTaskSchedulingParams: null,
  evalTaskGenerationInAdvanceDays: { [RecurringTaskPeriod.YEARLY]: 11 },
  evalTasks: [anInboxTask("1", { name: "Look back on the year" } as never)],
};

function show(
  options: {
    loaded?: object;
    without?: WorkspaceFeature[];
    phone?: boolean;
  } = {},
) {
  const posts = recordPosts();
  const rendered = renderRoute(page, {
    path: PATH,
    phone: options.phone,
    loaderData: { ...LOADED, ...options.loaded },
    action: posts.action,
    topLevelInfo:
      options.without === undefined
        ? {}
        : { workspace: aWorkspace(options.without) },
  });
  return { ...rendered, posts };
}

describe("the life plan settings page", () => {
  it("shows the birthday, how the plan is evaluated and its tasks", async () => {
    show();

    expect(
      (await screen.findAllByRole("button", { name: "Save" })).length,
    ).toBe(2);
    expect(field("birthYear")).toHaveValue("1990");
    expect(field("evalApproach")).toHaveValue(LifePlanEvalApproach.TASK);
    expect(field("evalTaskGenerationInAdvanceDaysForYearly")).toHaveValue("11");
    expect(field("evalTaskGenerationInAdvanceDaysForMonthly")).toBeNull();
    expect(field("evalTaskEisen")).toHaveValue(Eisen.IMPORTANT);
    expect(field("evalTaskDifficulty")).toHaveValue(Difficulty.EASY);
    expect(screen.getByText("Look back on the year")).toBeTruthy();
  });

  it("starts the eval tasks from how they are made now", async () => {
    show({
      loaded: {
        evalTaskGenParams: { eisen: Eisen.URGENT, difficulty: Difficulty.HARD },
      },
    });

    await screen.findByText("Eval Task Properties");
    expect(field("evalTaskEisen")).toHaveValue(Eisen.URGENT);
    expect(field("evalTaskDifficulty")).toHaveValue(Difficulty.HARD);
  });

  it("asks for the days ahead of a period once it is evaluated", async () => {
    const { user } = show();

    await user.click(await screen.findByRole("button", { name: "Monthly" }));

    expect(field("evalTaskGenerationInAdvanceDaysForMonthly")).toHaveValue("1");
  });

  it("asks nothing of the tasks when none are made", async () => {
    const { user, posts } = show();

    await screen.findByText("Eval Task Properties");
    await user.click(document.getElementById("approach-none") as HTMLElement);

    await waitFor(() =>
      expect(screen.queryByText("Eval Task Properties")).toBeNull(),
    );
    expect(field("evalPeriods")).toBeNull();
    await user.click(screen.getAllByRole("button", { name: "Save" })[1]);
    await expect
      .poll(() => posts.last())
      .toMatchObject({
        intent: "update-eval-settings",
        evalApproach: LifePlanEvalApproach.NONE,
      });
  });

  it("makes the eval tasks again", async () => {
    const { user, posts } = show();

    await user.click(await screen.findByRole("button", { name: "Regen" }));

    await expect.poll(() => posts.last()?.intent).toBe("regen");
  });

  it("stacks the fields on a phone", async () => {
    show({ phone: true });

    expect(await screen.findByText("Eval Task Properties")).toBeTruthy();
  });

  it("shows nothing without the life plan", async () => {
    show({ without: [WorkspaceFeature.LIFE_PLAN] });

    await screen.findByRole("link", { name: "Close" });
    expect(screen.queryByRole("button", { name: "Save" })).toBeNull();
  });

  itExplainsLoadErrors(page, {
    path: PATH,
    notFound: "Could not find the life plan settings!",
    error:
      "There was an error loading the life plan settings! Please try again!",
  });
});
