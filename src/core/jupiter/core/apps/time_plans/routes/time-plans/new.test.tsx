import { screen } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";
import { RecurringTaskPeriod, WorkspaceFeature } from "@jupiter/webapi-client";

import { makeApiError, validationErrorBody } from "#/core/testing/api-error";
import { apiClient } from "#/core/testing/fake-api-client";
import { actionArgs, loaderArgs } from "#/core/testing/route-args";
import {
  expectPost,
  locationOf,
  withSummaries,
} from "#/core/testing/route-cases";
import { CREATE_AND_ANOTHER_INTENT } from "#/core/infra/create-and-another";
import * as page from "#/core/apps/time_plans/routes/time-plans/new";
import { aLifePlan, anAspect } from "#/core/apps/life_plan/testing/life-plan";
import { renderRoute } from "#/core/testing/render";
import { aWorkspace } from "#/core/workspaces/testing/workspace";

vi.mock(
  "#/core/infra/api-clients.server",
  () => import("#/core/testing/fake-api-clients-server"),
);

const PATH = "/app/workspace/apps/time-plans/new";
const FORM = {
  rightNow: "2026-06-15",
  period: RecurringTaskPeriod.WEEKLY,
  questionRefIds: "q1,q2",
  aspectRefIds: "1,2",
  chapterRefIds: "",
  goalRefIds: "g",
  includeAspects: "on",
};

describe("the new time plan page", () => {
  it("loads the life plan, the questions and what goes in the note", async () => {
    withSummaries([], { aspects: [{ ref_id: "1" }] });
    apiClient.timePlans.timePlanQuestionFind.mockResolvedValue({
      questions: [{ ref_id: "q1" }],
      order_of_questions: {},
    } as never);
    apiClient.timePlans.timePlanLoadSettings.mockResolvedValue({
      include_aspects_in_note: true,
      include_goals_in_note: false,
    } as never);

    expect(await page.loader(loaderArgs(PATH))).toMatchObject({
      lifePlan: undefined,
      allAspects: [{ ref_id: "1" }],
      questions: [{ ref_id: "q1" }],
      includeAspectsInNote: true,
      includeGoalsInNote: false,
    });
  });

  it("makes the time plan with what it is about and opens it", async () => {
    await expectPost(page.action, {
      path: PATH,
      form: FORM,
      calls: "timePlans.timePlanCreate",
      with: {
        right_now: "2026-06-15",
        period: RecurringTaskPeriod.WEEKLY,
        question_ref_ids: ["q1", "q2"],
        aspect_ref_ids: ["1", "2"],
        chapter_ref_ids: undefined,
        goal_ref_ids: ["g"],
        include_aspects: true,
        include_goals: false,
      },
      returns: { new_time_plan: { ref_id: "tp" } },
      to: "/app/workspace/apps/time-plans/tp",
    });
  });

  it("asks no questions when none are picked", async () => {
    await expectPost(page.action, {
      path: PATH,
      form: { ...FORM, questionRefIds: "" },
      calls: "timePlans.timePlanCreate",
      with: expect.objectContaining({ question_ref_ids: [] }),
      returns: { new_time_plan: { ref_id: "tp" } },
      to: "/app/workspace/apps/time-plans/tp",
    });
  });

  it("comes back to make another", async () => {
    apiClient.timePlans.timePlanCreate.mockResolvedValue({
      new_time_plan: { ref_id: "tp" },
    } as never);

    const result = await page.action(
      actionArgs(PATH, { ...FORM, intent: CREATE_AND_ANOTHER_INTENT }),
    );

    expect(locationOf(result)).toMatch(/time-plans\/new\?/u);
  });

  it("shows what the WebAPI refused", async () => {
    apiClient.timePlans.timePlanCreate.mockRejectedValue(
      makeApiError(
        409,
        validationErrorBody("body", "Time plan already exists"),
      ),
    );

    expect(await page.action(actionArgs(PATH, FORM))).toMatchObject({
      theType: "some-error-no-data",
    });
  });
});

function aQuestion(refId: string, name: string, period: RecurringTaskPeriod) {
  return {
    ref_id: refId,
    version: 1,
    archived: false,
    created_time: "2026-06-01T09:00:00Z",
    last_modified_time: "2026-06-01T09:00:00Z",
    name,
    time_plan_domain_ref_id: "1",
    period,
  };
}

function field(name: string): HTMLInputElement {
  return document.querySelector(`input[name="${name}"]`) as HTMLInputElement;
}

// Two questions for a week, asked in the order 2, 1, and one for a month.
const LOADED = {
  lifePlan: aLifePlan(),
  allAspects: [anAspect("1", "Life", null)],
  allChapters: [],
  allGoals: [],
  allMilestones: [],
  questions: [
    aQuestion("1", "What went well?", RecurringTaskPeriod.WEEKLY),
    aQuestion("2", "What is first?", RecurringTaskPeriod.WEEKLY),
    aQuestion("3", "What is the theme?", RecurringTaskPeriod.MONTHLY),
  ],
  orderOfQuestions: { [RecurringTaskPeriod.WEEKLY]: ["2", "1"] },
  includeAspectsInNote: true,
  includeGoalsInNote: false,
};

function show(
  options: { query?: string; lifePlan?: boolean; loaded?: object } = {},
) {
  return renderRoute(page, {
    path: `${PATH}${options.query ?? ""}`,
    loaderData: { ...LOADED, ...options.loaded },
    topLevelInfo:
      options.lifePlan === false
        ? { workspace: aWorkspace([WorkspaceFeature.LIFE_PLAN]) }
        : {},
  });
}

describe("the page", () => {
  it("makes a plan of this week, asking its questions in order", async () => {
    show();

    expect(await screen.findByRole("button", { name: "Create" })).toBeEnabled();
    expect(field("rightNow")).toHaveValue("2026-06-15");
    expect(field("period")).toHaveValue(RecurringTaskPeriod.WEEKLY);
    const questions = screen
      .getAllByText(/^What/u)
      .map((question) => question.textContent);
    expect(questions).toEqual(["What is first?", "What went well?"]);
    expect(field("questionRefIds")).toHaveValue("2,1");
    expect(screen.getByRole("combobox", { name: "Aspect" })).toBeTruthy();
    expect(screen.queryByText("Include Aspects Of The Life Plan")).toBeNull();
  });

  it("starts at the day and period it is asked for", async () => {
    show({ query: "?initialRightNow=2026-07-01&initialPeriod=monthly" });

    await screen.findByRole("button", { name: "Create" });
    expect(field("rightNow")).toHaveValue("2026-07-01");
    expect(field("period")).toHaveValue(RecurringTaskPeriod.MONTHLY);
    expect(field("questionRefIds")).toHaveValue("3");
    expect(screen.getByText("Include Aspects Of The Life Plan")).toBeTruthy();
    expect(screen.queryByText("Include Goals Of The Life Plan")).toBeNull();
  });

  it("asks the questions of the period picked, in any order for one with none set", async () => {
    const { user } = show();

    await user.click(await screen.findByRole("button", { name: "Monthly" }));
    expect(field("questionRefIds")).toHaveValue("3");
    await user.click(screen.getByRole("button", { name: "Yearly" }));
    expect(field("questionRefIds")).toHaveValue("");
    expect(screen.getByText("Include Goals Of The Life Plan")).toBeTruthy();
  });

  it("leaves out the questions not picked", async () => {
    const { user } = show();

    await user.click(await screen.findByText("What went well?"));
    expect(field("questionRefIds")).toHaveValue("2");
    await user.click(screen.getByText("What went well?"));
    expect(field("questionRefIds")).toHaveValue("2,1");
  });

  it("asks nothing of the life plan without it", async () => {
    show({ lifePlan: false });

    await screen.findByRole("button", { name: "Create" });
    expect(screen.queryByRole("combobox", { name: "Aspect" })).toBeNull();
  });

  it("asks nothing of the life plan when there is none yet", async () => {
    show({ loaded: { lifePlan: undefined } });

    await screen.findByRole("button", { name: "Create" });
    expect(screen.queryByRole("combobox", { name: "Aspect" })).toBeNull();
  });

  it("says so when it fails", async () => {
    renderRoute(page, {
      path: PATH,
      loader: () => {
        throw new Response("", { status: 500 });
      },
    });

    expect(
      await screen.findByText(
        "There was an error creating the time plan! Please try again!",
      ),
    ).toBeTruthy();
  });
});
