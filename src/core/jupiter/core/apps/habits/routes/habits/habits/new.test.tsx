import { screen } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";
import { Difficulty, Eisen, RecurringTaskPeriod } from "@jupiter/webapi-client";

import { makeApiError, validationErrorBody } from "#/core/testing/api-error";
import { apiClient } from "#/core/testing/fake-api-client";
import { actionArgs, loaderArgs } from "#/core/testing/route-args";
import { renderRoute } from "#/core/testing/render";
import { itExplainsLoadErrors, recordPosts } from "#/core/testing/route-page";
import {
  expectPost,
  locationOf,
  withSummaries,
} from "#/core/testing/route-cases";
import { CREATE_AND_ANOTHER_INTENT } from "#/core/infra/create-and-another";
import { aLifePlan, anAspect } from "#/core/apps/life_plan/testing/life-plan";
import * as page from "#/core/apps/habits/routes/habits/habits/new";

vi.mock(
  "#/core/infra/api-clients.server",
  () => import("#/core/testing/fake-api-clients-server"),
);

const PATH = "/app/workspace/apps/habits/habits/new";
const FORM = {
  name: "Run",
  period: RecurringTaskPeriod.WEEKLY,
  eisen: Eisen.REGULAR,
  difficulty: Difficulty.EASY,
};

describe("the new habit page", () => {
  it("loads the life plan and the stacks", async () => {
    withSummaries([], { root_aspect: { ref_id: "1" } });
    apiClient.habits.habitStackFind.mockResolvedValue({
      entries: [{ habit_stack: { ref_id: "s1" } }],
    } as never);

    expect(await page.loader(loaderArgs(PATH))).toMatchObject({
      rootAspect: { ref_id: "1" },
      allStacks: [{ ref_id: "s1" }],
      timePlan: null,
    });
  });

  it("makes the habit and opens it", async () => {
    await expectPost(page.action, {
      path: PATH,
      form: FORM,
      calls: "habits.habitCreate",
      with: expect.objectContaining({
        name: "Run",
        period: RecurringTaskPeriod.WEEKLY,
      }),
      returns: { new_habit: { ref_id: "1" } },
      to: "/app/workspace/apps/habits/habits/1",
    });
  });

  it("goes back to the initiative it was made for, to set its target", async () => {
    await expectPost(page.action, {
      path: `${PATH}?forInitiative=3&initiativeRole=effort`,
      form: FORM,
      calls: "habits.habitCreate",
      with: expect.objectContaining({ name: "Run" }),
      returns: { new_habit: { ref_id: "7" } },
      to: "/app/workspace/apps/initiatives/3/measures/new?role=effort&subject=Habit%3Astd%3A7",
    });
  });

  it("comes back to make another", async () => {
    apiClient.habits.habitCreate.mockResolvedValue({
      new_habit: { ref_id: "1" },
    } as never);

    const result = await page.action(
      actionArgs(PATH, { intent: CREATE_AND_ANOTHER_INTENT, ...FORM }),
    );

    expect(locationOf(result)).toMatch(/habits\/new\?/u);
  });

  it("shows what the WebAPI refused", async () => {
    apiClient.habits.habitCreate.mockRejectedValue(
      makeApiError(422, validationErrorBody("name", "Too long")),
    );

    expect(await page.action(actionArgs(PATH, FORM))).toMatchObject({
      theType: "some-error-no-data",
    });
  });
});

describe("the new habit page, shown", () => {
  function showWithPosts() {
    const posts = recordPosts();
    const rendered = renderRoute(page, {
      path: PATH,
      loaderData: {
        rootAspect: anAspect("1", "Life", null),
        lifePlan: aLifePlan(),
        allAspects: [anAspect("1", "Life", null)],
        allChapters: [],
        allGoals: [],
        allMilestones: [],
        allStacks: [],
        timePlan: null,
      },
      action: posts.action,
    });
    return { ...rendered, posts };
  }

  it("posts the habit to make", async () => {
    const { user, posts } = showWithPosts();

    await user.type(await screen.findByLabelText("Name"), "Stretch");
    await user.click(screen.getByRole("button", { name: "Create" }));

    await expect
      .poll(() => posts.last())
      .toMatchObject({ intent: "create", name: "Stretch" });
  });

  it("makes it and starts the next one on ↵, from the name, which has the focus", async () => {
    const { user, posts } = showWithPosts();

    const name = await screen.findByLabelText("Name");
    expect(name).toHaveFocus();
    await user.click(screen.getByRole("button", { name: "Weekly" }));
    await user.type(name, "Stretch{Enter}");

    await expect
      .poll(() => posts.last())
      .toMatchObject({
        intent: "create-and-another",
        name: "Stretch",
        period: "weekly",
        eisen: "regular",
      });
    expect(posts.all).toHaveLength(1);
  });

  it("makes it and opens it on ⌘↵", async () => {
    const { user, posts } = showWithPosts();

    await user.type(await screen.findByLabelText("Name"), "Stretch");
    await user.keyboard("{Control>}{Enter}{/Control}");

    await expect
      .poll(() => posts.last())
      .toMatchObject({ intent: "create", name: "Stretch" });
  });

  itExplainsLoadErrors(page, {
    path: PATH,
    notFound: "Could not find the habit!",
    error: "There was an error creating the habit! Please try again!",
  });
});
