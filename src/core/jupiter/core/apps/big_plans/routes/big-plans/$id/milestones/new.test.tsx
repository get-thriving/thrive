import { screen } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";

import { makeApiError, validationErrorBody } from "#/core/testing/api-error";
import { apiClient } from "#/core/testing/fake-api-client";
import { actionArgs } from "#/core/testing/route-args";
import { renderRoute } from "#/core/testing/render";
import { itExplainsLoadErrors, recordPosts } from "#/core/testing/route-page";
import { expectPost, locationOf } from "#/core/testing/route-cases";
import { CREATE_AND_ANOTHER_INTENT } from "#/core/infra/create-and-another";
import * as page from "#/core/apps/big_plans/routes/big-plans/$id/milestones/new";

vi.mock(
  "#/core/infra/api-clients.server",
  () => import("#/core/testing/fake-api-clients-server"),
);

const PATH = "/app/workspace/apps/big-plans/3/milestones/new";
const PARAMS = { id: "3" };
const FORM = { name: "Boxes packed", date: "2026-07-01" };

describe("the new milestone page", () => {
  it("adds the milestone to the big plan and opens it", async () => {
    await expectPost(page.action, {
      path: PATH,
      params: PARAMS,
      form: FORM,
      calls: "bigPlans.bigPlanMilestoneCreate",
      with: { big_plan_ref_id: "3", date: "2026-07-01", name: "Boxes packed" },
      returns: { new_big_plan_milestone: { ref_id: "m1" } },
      to: "/app/workspace/apps/big-plans/3/milestones/m1",
    });
  });

  it("comes back to add another", async () => {
    apiClient.bigPlans.bigPlanMilestoneCreate.mockResolvedValue({
      new_big_plan_milestone: { ref_id: "m1" },
    } as never);

    const result = await page.action(
      actionArgs(PATH, { intent: CREATE_AND_ANOTHER_INTENT, ...FORM }, PARAMS),
    );

    expect(locationOf(result)).toMatch(/milestones\/new\?/u);
  });

  it("shows what the WebAPI refused", async () => {
    apiClient.bigPlans.bigPlanMilestoneCreate.mockRejectedValue(
      makeApiError(422, validationErrorBody("date", "After the plan")),
    );

    expect(await page.action(actionArgs(PATH, FORM, PARAMS))).toMatchObject({
      theType: "some-error-no-data",
    });
  });
});

describe("the new milestone page, shown", () => {
  const PATTERN = "/app/workspace/apps/big-plans/:id/milestones/new";

  it("posts the milestone to add", async () => {
    const posts = recordPosts();
    const { user } = renderRoute(page, {
      path: PATH,
      pattern: PATTERN,
      loaderData: {},
      action: posts.action,
    });

    await user.type(await screen.findByLabelText("Name"), "Boxes packed");
    await user.click(screen.getByRole("button", { name: "Create" }));

    await expect
      .poll(() => posts.last())
      .toMatchObject({ intent: "create", name: "Boxes packed" });
  });

  itExplainsLoadErrors(page, {
    path: PATH,
    pattern: PATTERN,
    error: "There was an error creating the milestone! Please try again!",
  });
});
