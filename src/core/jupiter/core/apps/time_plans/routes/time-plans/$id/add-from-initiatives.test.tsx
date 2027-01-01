import type { InitiativeFindResultEntry } from "@jupiter/webapi-client";
import {
  InitiativeStatus,
  NamedEntityTag,
  RecurringTaskPeriod,
  TimePlanActivityFeasability,
  TimePlanActivityKind,
  WorkspaceFeature,
} from "@jupiter/webapi-client";
import { screen } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";

import {
  aCheckEntry,
  aGymEntry,
  aMealsEntry,
  anInitiative,
  anInitiativeFound,
} from "#/core/apps/initiatives/testing/initiative";
import * as page from "#/core/apps/time_plans/routes/time-plans/$id/add-from-initiatives";
import { anActivity } from "#/core/apps/time_plans/testing/activity";
import { field } from "#/core/apps/time_plans/testing/task-picker-page";
import { aTimePlan } from "#/core/apps/time_plans/testing/time-plan";
import { makeApiError, validationErrorBody } from "#/core/testing/api-error";
import { apiClient } from "#/core/testing/fake-api-client";
import { renderRoute } from "#/core/testing/render";
import { actionArgs, loaderArgs } from "#/core/testing/route-args";
import {
  expectPost,
  locationOf,
  withSummaries,
} from "#/core/testing/route-cases";
import { itExplainsLoadErrors, recordPosts } from "#/core/testing/route-page";

vi.mock(
  "#/core/infra/api-clients.server",
  () => import("#/core/testing/fake-api-clients-server"),
);

const PLAN = "/app/workspace/apps/time-plans/tp?time-plan%5Bview%5D=calendar";
const PATH =
  "/app/workspace/apps/time-plans/tp/add-from-initiatives?time-plan%5Bview%5D=calendar";
const PATTERN = "/app/workspace/apps/time-plans/:id/add-from-initiatives";
const PARAMS = { id: "tp" };
const PICK = {
  kind: TimePlanActivityKind.FINISH,
  feasability: TimePlanActivityFeasability.MUST_DO,
};

describe("the loader", () => {
  function withPlan(period: RecurringTaskPeriod, closed: WorkspaceFeature[]) {
    withSummaries(closed);
    apiClient.timePlans.timePlanLoad.mockResolvedValue({
      time_plan: aTimePlan("tp", { period }),
      activities: [{ ref_id: "a" }],
    } as never);
    apiClient.initiatives.initiativeFind.mockResolvedValue({
      entries: [{ initiative: { ref_id: "1" } }],
    } as never);
    const due = {
      would_generate_in_time_plan: true,
      has_uncompleted_historical_inbox_tasks: false,
    };
    apiClient.habits.habitFindSuitableForTimePlan.mockResolvedValue({
      entries: [{ habit: { ref_id: "2" }, ...due }],
    } as never);
    apiClient.chores.choreFindSuitableForTimePlan.mockResolvedValue({
      entries: [{ chore: { ref_id: "3" }, ...due }],
    } as never);
  }

  it("loads the initiatives that are not finished, and what is due in the plan", async () => {
    withPlan(RecurringTaskPeriod.WEEKLY, []);

    expect(await page.loader(loaderArgs(PATH, PARAMS))).toMatchObject({
      timePlan: { ref_id: "tp" },
      activities: [{ ref_id: "a" }],
      initiatives: [{ initiative: { ref_id: "1" } }],
      tags: ["BigPlan", "Habit", "Chore"],
      due: ["Habit:std:2", "Chore:std:3"],
    });
    expect(apiClient.initiatives.initiativeFind).toHaveBeenCalledWith(
      expect.objectContaining({
        include_measures: true,
        filter_statuses: [
          InitiativeStatus.IN_PROGRESS,
          InitiativeStatus.NOT_STARTED,
        ],
      }),
    );
  });

  it.each([
    [RecurringTaskPeriod.QUARTERLY, [], ["BigPlan"]],
    [
      RecurringTaskPeriod.DAILY,
      [WorkspaceFeature.HABITS, WorkspaceFeature.CHORES],
      ["BigPlan"],
    ],
  ])(
    "asks for no habits or chores for a %s plan without %o",
    async (period, closed, tags) => {
      withPlan(period, closed);

      expect(await page.loader(loaderArgs(PATH, PARAMS))).toMatchObject({
        tags,
        due: [],
      });
      expect(
        apiClient.habits.habitFindSuitableForTimePlan,
      ).not.toHaveBeenCalled();
      expect(
        apiClient.chores.choreFindSuitableForTimePlan,
      ).not.toHaveBeenCalled();
    },
  );

  it("is not found for a plan that is not there", async () => {
    withPlan(RecurringTaskPeriod.WEEKLY, []);
    apiClient.timePlans.timePlanLoad.mockRejectedValue(makeApiError(404));

    await expect(page.loader(loaderArgs(PATH, PARAMS))).rejects.toMatchObject({
      status: 404,
    });
  });
});

describe("the action", () => {
  it("adds each to the plan as what it is, and goes back to it", async () => {
    apiClient.timePlans.timePlanAssociateWithBigPlans.mockResolvedValue(
      {} as never,
    );
    apiClient.timePlans.timePlanAssociateWithHabits.mockResolvedValue(
      {} as never,
    );

    await expectPost(page.action, {
      path: PATH,
      params: PARAMS,
      form: {
        intent: "add",
        targets: "Habit:std:2,Chore:std:3,BigPlan:std:4,Habit:std:5",
        ...PICK,
      },
      calls: "timePlans.timePlanAssociateWithChores",
      with: { ref_id: "tp", chore_ref_ids: ["3"], ...PICK },
      to: PLAN,
    });
    expect(
      apiClient.timePlans.timePlanAssociateWithHabits,
    ).toHaveBeenCalledWith({
      ref_id: "tp",
      habit_ref_ids: ["2", "5"],
      ...PICK,
    });
    expect(
      apiClient.timePlans.timePlanAssociateWithBigPlans,
    ).toHaveBeenCalledWith({
      ref_id: "tp",
      big_plan_ref_ids: ["4"],
      override_existing_dates: false,
      ...PICK,
    });
  });

  it("adds nothing when nothing is picked", async () => {
    const result = await page.action(
      actionArgs(PATH, { intent: "add", targets: "", ...PICK }, PARAMS),
    );

    // Any call to the WebAPI would fail, as none is set up.
    expect(locationOf(result)).toBe(PLAN);
  });

  it("refuses what a plan can't have", async () => {
    await expect(
      page.action(
        actionArgs(
          PATH,
          { intent: "add", targets: "Metric:std:1", ...PICK },
          PARAMS,
        ),
      ),
    ).rejects.toMatchObject({ status: 400 });
  });

  it("shows what the WebAPI refused", async () => {
    apiClient.timePlans.timePlanAssociateWithHabits.mockRejectedValue(
      makeApiError(422, validationErrorBody("ref_id", "Not allowed")),
    );

    expect(
      await page.action(
        actionArgs(
          PATH,
          { intent: "add", targets: "Habit:std:2", ...PICK },
          PARAMS,
        ),
      ),
    ).toMatchObject({ theType: "some-error-no-data" });
  });
});

describe("the page", () => {
  const HEALTH = anInitiativeFound(anInitiative("1", "Health"), {
    measures: [aGymEntry(), aMealsEntry(), aCheckEntry()],
  });
  const STRONG = anInitiativeFound(anInitiative("2", "Be strong"), {
    measures: [aGymEntry({ measure: { ref_id: "16" } })],
  });

  function show(
    options: {
      initiatives?: InitiativeFindResultEntry[];
      archived?: boolean;
    } = {},
  ) {
    const posts = recordPosts();
    const rendered = renderRoute(page, {
      path: PATH,
      pattern: PATTERN,
      loaderData: {
        timePlan: aTimePlan("tp", { archived: options.archived ?? false }),
        activities: [anActivity("a", "Chore:std:23")],
        initiatives: options.initiatives ?? [HEALTH, STRONG],
        tags: [
          NamedEntityTag.BIG_PLAN,
          NamedEntityTag.HABIT,
          NamedEntityTag.CHORE,
        ],
        due: ["Habit:std:22", "Chore:std:23"],
      },
      action: posts.action,
    });
    return { ...rendered, posts };
  }

  it("adds what is picked, once when it is in two initiatives", async () => {
    const { user, posts } = show();

    expect(await screen.findByRole("button", { name: "Add" })).toBeDisabled();
    expect(
      screen.getByText("In this plan already: Plan the meals."),
    ).toBeTruthy();
    await user.click(screen.getAllByText("Go to the gym")[1]);
    expect(field("targets")).toHaveValue("Habit:std:22");
    await user.click(screen.getByText(aCheckEntry().big_plan!.name));
    await user.click(screen.getByRole("button", { name: "Add 2" }));

    await expect
      .poll(() => posts.last())
      .toEqual({
        intent: "add",
        targets: "Habit:std:22,BigPlan:std:24",
        kind: TimePlanActivityKind.FINISH,
        feasability: TimePlanActivityFeasability.NICE_TO_HAVE,
      });
  });

  it("unpicks what is picked", async () => {
    const { user } = show({ initiatives: [HEALTH] });

    await user.click(await screen.findByText("Go to the gym"));
    await user.click(screen.getByText("Go to the gym"));

    expect(field("targets")).toHaveValue("");
    expect(screen.getByRole("button", { name: "Add" })).toBeDisabled();
  });

  it("says so when no initiative has something for the plan", async () => {
    show({ initiatives: [] });

    expect(
      await screen.findByText(/No initiative that goes on in this period/u),
    ).toBeTruthy();
    expect(screen.getByRole("link", { name: "Close" })).toHaveAttribute(
      "href",
      PLAN,
    );
  });

  it("changes nothing in an archived plan", async () => {
    const { user } = show({ archived: true, initiatives: [HEALTH] });

    await user.click(await screen.findByText("Go to the gym"));
    expect(screen.getByRole("button", { name: "Add 1" })).toBeDisabled();
  });

  itExplainsLoadErrors(page, {
    path: PATH,
    pattern: PATTERN,
    notFound: "Could not find time plan #tp!",
    error: "There was an error loading time plan #tp! Please try again!",
  });
});
