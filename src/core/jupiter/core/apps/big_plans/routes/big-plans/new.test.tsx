import { screen } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";
import { Difficulty, Eisen } from "@jupiter/webapi-client";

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
import * as page from "#/core/apps/big_plans/routes/big-plans/new";

vi.mock(
  "#/core/infra/api-clients.server",
  () => import("#/core/testing/fake-api-clients-server"),
);

const PATH = "/app/workspace/apps/big-plans/new";
const FORM = {
  name: "Move house",
  eisen: Eisen.IMPORTANT,
  difficulty: Difficulty.HARD,
};

describe("the new big plan page", () => {
  it("loads the life plan and the other big plans", async () => {
    withSummaries([], { big_plans: [{ ref_id: "2" }] });

    expect(await page.loader(loaderArgs(PATH))).toMatchObject({
      allBigPlans: [{ ref_id: "2" }],
      timePlan: null,
    });
  });

  it("makes the big plan and opens it", async () => {
    await expectPost(page.action, {
      path: PATH,
      form: FORM,
      calls: "bigPlans.bigPlanCreate",
      with: expect.objectContaining({ name: "Move house" }),
      returns: { new_big_plan: { ref_id: "3" } },
      to: "/app/workspace/apps/big-plans/3",
    });
  });

  it("goes back to the initiative it was made for, to set its target", async () => {
    await expectPost(page.action, {
      path: `${PATH}?forInitiative=3&initiativeRole=effort`,
      form: FORM,
      calls: "bigPlans.bigPlanCreate",
      with: expect.objectContaining({ name: "Move house" }),
      returns: { new_big_plan: { ref_id: "7" } },
      to: "/app/workspace/apps/initiatives/3/measures/new?role=effort&subject=BigPlan%3Astd%3A7",
    });
  });

  it("comes back to make another", async () => {
    apiClient.bigPlans.bigPlanCreate.mockResolvedValue({
      new_big_plan: { ref_id: "3" },
    } as never);

    const result = await page.action(
      actionArgs(PATH, { intent: CREATE_AND_ANOTHER_INTENT, ...FORM }),
    );

    expect(locationOf(result)).toMatch(/big-plans\/new\?/u);
  });

  it("shows what the WebAPI refused", async () => {
    apiClient.bigPlans.bigPlanCreate.mockRejectedValue(
      makeApiError(422, validationErrorBody("name", "Too long")),
    );

    expect(await page.action(actionArgs(PATH, FORM))).toMatchObject({
      theType: "some-error-no-data",
    });
  });
});

describe("the new big plan page, shown", () => {
  it("posts the big plan to make", async () => {
    const posts = recordPosts();
    const { user } = renderRoute(page, {
      path: PATH,
      loaderData: {
        rootAspect: anAspect("1", "Life", null),
        lifePlan: aLifePlan(),
        allAspects: [anAspect("1", "Life", null)],
        allChapters: [],
        allGoals: [],
        allMilestones: [],
        allBigPlans: [],
        timePlan: null,
      },
      action: posts.action,
    });

    await user.type(await screen.findByLabelText("Name"), "Marathon");
    await user.click(screen.getByRole("button", { name: "Create" }));

    await expect
      .poll(() => posts.last())
      .toMatchObject({ intent: "create", name: "Marathon" });
  });

  itExplainsLoadErrors(page, {
    path: PATH,
    error: "There was an error creating the big plan! Please try again!",
  });
});
