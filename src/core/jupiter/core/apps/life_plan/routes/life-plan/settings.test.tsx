import { screen, waitFor } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";
import {
  Difficulty,
  Eisen,
  LifePlanEvalApproach,
  RecurringTaskPeriod,
  WorkspaceFeature,
} from "@jupiter/webapi-client";

import { makeApiError, validationErrorBody } from "#/core/testing/api-error";
import { apiClient } from "#/core/testing/fake-api-client";
import { actionArgs, loaderArgs } from "#/core/testing/route-args";
import { renderRoute } from "#/core/testing/render";
import { itExplainsLoadErrors, recordPosts } from "#/core/testing/route-page";
import { withSummaries } from "#/core/testing/route-cases";
import { aLifePlan } from "#/core/apps/life_plan/testing/life-plan";
import { anInboxTask } from "#/core/common/sub/inbox_tasks/testing/inbox-task";
import { aWorkspace } from "#/core/workspaces/testing/workspace";
import * as page from "#/core/apps/life_plan/routes/life-plan/settings";

vi.mock(
  "#/core/infra/api-clients.server",
  () => import("#/core/testing/fake-api-clients-server"),
);

const PATH = "/app/workspace/apps/life-plan/settings";

// Evaluated each year, eleven days ahead, by an eval task.
const EVAL_SETTINGS = {
  eval_periods: [RecurringTaskPeriod.YEARLY, RecurringTaskPeriod.WEEKLY],
  eval_approach: LifePlanEvalApproach.TASK,
  eval_task_gen_params: null,
  eval_task_scheduling_params: null,
  eval_task_generation_in_advance_days: { [RecurringTaskPeriod.YEARLY]: 11 },
  eval_tasks: [anInboxTask("1", { name: "Look back on the year" } as never)],
};

describe("the life plan settings' loader", () => {
  it("loads the life plan and how it is evaluated", async () => {
    withSummaries([], { life_plan: { ref_id: "lp" } });
    apiClient.lifePlan.lifePlanLoadEvalSettings.mockResolvedValue(
      EVAL_SETTINGS as never,
    );

    expect(await page.loader(loaderArgs(PATH))).toEqual({
      lifePlan: { ref_id: "lp" },
      evalSettings: EVAL_SETTINGS,
      evalTasks: EVAL_SETTINGS.eval_tasks,
    });
  });
});

describe("the life plan settings' action", () => {
  it("saves the birthday as its row, and stays", async () => {
    apiClient.lifePlan.lifePlanUpdate.mockResolvedValue({} as never);

    expect(
      await page.action(
        actionArgs(PATH, {
          intent: "row",
          row: "birthday",
          birthday: "12 Mar",
        }),
      ),
    ).toMatchObject({ theType: "no-error-no-data" });
    expect(apiClient.lifePlan.lifePlanUpdate).toHaveBeenCalledWith({
      birthday: { should_change: true, value: "12 Mar" },
      birth_year: { should_change: false },
    });
  });

  it("saves the year of birth as its row", async () => {
    apiClient.lifePlan.lifePlanUpdate.mockResolvedValue({} as never);

    await page.action(
      actionArgs(PATH, { intent: "row", row: "birth-year", birthYear: "1990" }),
    );

    expect(apiClient.lifePlan.lifePlanUpdate).toHaveBeenCalledWith({
      birthday: { should_change: false },
      birth_year: { should_change: true, value: 1990 },
    });
  });

  it("saves an eval row through its update, from the settings as they are", async () => {
    apiClient.lifePlan.lifePlanLoadEvalSettings.mockResolvedValue(
      EVAL_SETTINGS as never,
    );
    apiClient.lifePlan.lifePlanUpdateEvalSettings.mockResolvedValue(
      {} as never,
    );

    await page.action(
      actionArgs(PATH, {
        intent: "row",
        row: "eval-periods",
        periods: "yearly,monthly",
      }),
    );

    expect(apiClient.lifePlan.lifePlanUpdateEvalSettings).toHaveBeenCalledWith(
      expect.objectContaining({
        eval_periods: { should_change: true, value: ["yearly", "monthly"] },
        eval_task_generation_in_advance_days: {
          should_change: true,
          value: { yearly: 11, monthly: 1 },
        },
      }),
    );
  });

  it("makes the evaluation tasks again", async () => {
    apiClient.lifePlan.lifePlanRegen.mockResolvedValue({} as never);

    expect(
      await page.action(actionArgs(PATH, { intent: "regen" })),
    ).toMatchObject({ theType: "no-error-no-data" });
    expect(apiClient.lifePlan.lifePlanRegen).toHaveBeenCalledWith({});
  });

  it("shows what the WebAPI refused", async () => {
    apiClient.lifePlan.lifePlanUpdate.mockRejectedValue(
      makeApiError(422, validationErrorBody("birthday", "Not a day")),
    );

    expect(
      await page.action(
        actionArgs(PATH, { intent: "row", row: "birthday", birthday: "x" }),
      ),
    ).toMatchObject({ theType: "some-error-no-data" });
  });
});

function field(name: string): HTMLInputElement {
  return document.querySelector(`input[name="${name}"]`) as HTMLInputElement;
}

const days = (period: string) =>
  document.getElementById(`days-in-advance-${period}`) as HTMLInputElement;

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
    loaderData: {
      lifePlan: aLifePlan(),
      evalSettings: { ...EVAL_SETTINGS, ...options.loaded },
      evalTasks: EVAL_SETTINGS.eval_tasks,
    },
    action: posts.action,
    topLevelInfo:
      options.without === undefined
        ? {}
        : { workspace: aWorkspace(options.without) },
  });
  return { ...rendered, posts };
}

describe("the life plan settings page", () => {
  it("shows the birthday, how the plan is evaluated and its tasks, with no Save", async () => {
    show();

    expect(await screen.findByRole("button", { name: "Regen" })).toBeTruthy();
    expect(screen.queryByRole("button", { name: "Save" })).toBeNull();
    expect(
      screen.getByRole("combobox", { name: "Your Birth Year" }),
    ).toHaveValue("1990");
    expect(days("yearly")).toHaveValue(11);
    expect(days("monthly")).toBeNull();
    expect(field("evalTaskEisen")).toHaveValue(Eisen.IMPORTANT);
    expect(field("evalTaskDifficulty")).toHaveValue(Difficulty.EASY);
    expect(screen.getByText("Look back on the year")).toBeTruthy();
  });

  it("starts the eval tasks from how they are made now", async () => {
    show({
      loaded: {
        eval_task_gen_params: {
          eisen: Eisen.URGENT,
          difficulty: Difficulty.HARD,
        },
      },
    });

    await screen.findByText("Eval Task Properties");
    expect(field("evalTaskEisen")).toHaveValue(Eisen.URGENT);
    expect(field("evalTaskDifficulty")).toHaveValue(Difficulty.HARD);
  });

  it("saves a period evaluated as its row, and asks for its days ahead", async () => {
    const { user, posts } = show();

    await user.click(await screen.findByRole("button", { name: "Monthly" }));

    await expect
      .poll(() => posts.last())
      .toEqual({
        intent: "row",
        row: "eval-periods",
        periods: "yearly,monthly",
      });
    expect(days("monthly")).toHaveValue(1);
  });

  it("holds the last period taken away", async () => {
    const { user, posts } = show();

    await user.click(await screen.findByRole("button", { name: "Yearly" }));

    await waitFor(() =>
      expect(
        document
          .querySelector("[data-inline-row='eval-periods']")
          ?.getAttribute("data-inline-state"),
      ).toBe("held"),
    );
    expect(posts.all).toHaveLength(0);
  });

  it("saves the approach as its row, and asks nothing of the tasks when none are made", async () => {
    const { user, posts } = show();

    await screen.findByText("Eval Task Properties");
    await user.click(document.getElementById("approach-none") as HTMLElement);

    await expect
      .poll(() => posts.last())
      .toEqual({
        intent: "row",
        row: "eval-approach",
        evalApproach: LifePlanEvalApproach.NONE,
      });
    await waitFor(() =>
      expect(screen.queryByText("Eval Task Properties")).toBeNull(),
    );
    expect(
      document.querySelector("[data-inline-row='eval-periods']"),
    ).toBeNull();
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
    expect(screen.queryByRole("button", { name: "Regen" })).toBeNull();
  });

  itExplainsLoadErrors(page, {
    path: PATH,
    notFound: "Could not find the life plan settings!",
    error:
      "There was an error loading the life plan settings! Please try again!",
  });
});
