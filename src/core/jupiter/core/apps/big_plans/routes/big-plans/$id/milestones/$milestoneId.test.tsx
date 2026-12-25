import { screen } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";

import { makeApiError } from "#/core/testing/api-error";
import { apiClient } from "#/core/testing/fake-api-client";
import { loaderArgs } from "#/core/testing/route-args";
import { renderRoute } from "#/core/testing/render";
import { itExplainsLoadErrors, recordPosts } from "#/core/testing/route-page";
import { expectPost } from "#/core/testing/route-cases";
import { aBigPlanMilestone } from "#/core/apps/big_plans/testing/big-plan";
import * as page from "#/core/apps/big_plans/routes/big-plans/$id/milestones/$milestoneId";

vi.mock(
  "#/core/infra/api-clients.server",
  () => import("#/core/testing/fake-api-clients-server"),
);

const PATH = "/app/workspace/apps/big-plans/3/milestones/m1";
const PARAMS = { id: "3", milestoneId: "m1" };
const BIG_PLAN = "/app/workspace/apps/big-plans/3";

describe("the milestone page", () => {
  it("loads the milestone", async () => {
    apiClient.bigPlans.bigPlanMilestoneLoad.mockResolvedValue({
      big_plan_milestone: { ref_id: "m1" },
    } as never);

    expect(await page.loader(loaderArgs(PATH, PARAMS))).toEqual({
      milestone: { ref_id: "m1" },
    });
  });

  it("is not found for a milestone that is not there", async () => {
    apiClient.bigPlans.bigPlanMilestoneLoad.mockRejectedValue(
      makeApiError(404),
    );

    await expect(page.loader(loaderArgs(PATH, PARAMS))).rejects.toMatchObject({
      status: 404,
    });
  });

  it("saves the milestone and goes back to the big plan", async () => {
    await expectPost(page.action, {
      path: PATH,
      params: PARAMS,
      form: { intent: "update", name: "Boxes packed", date: "2026-07-02" },
      calls: "bigPlans.bigPlanMilestoneUpdate",
      with: {
        ref_id: "m1",
        name: { should_change: true, value: "Boxes packed" },
        date: { should_change: true, value: "2026-07-02" },
      },
      to: BIG_PLAN,
    });
  });

  it.each([
    ["archive", "bigPlanMilestoneArchive"],
    ["remove", "bigPlanMilestoneRemove"],
  ])("does %s", async (intent, method) => {
    await expectPost(page.action, {
      path: PATH,
      params: PARAMS,
      form: { intent },
      calls: `bigPlans.${method}`,
      with: { ref_id: "m1" },
      to: BIG_PLAN,
    });
  });
});

describe("the milestone page, shown", () => {
  const PATTERN = "/app/workspace/apps/big-plans/:id/milestones/:milestoneId";
  const HALF_WAY = aBigPlanMilestone("m1", "Half way", "3", "2026-08-01");

  function show(milestone: object = HALF_WAY) {
    const posts = recordPosts();
    const rendered = renderRoute(page, {
      path: PATH,
      pattern: PATTERN,
      loaderData: { milestone },
      action: posts.action,
    });
    return { ...rendered, posts };
  }

  it("shows the milestone and saves it", async () => {
    const { user, posts } = show();

    const name = await screen.findByLabelText("Name");
    expect(name).toHaveValue("Half way");
    await user.clear(name);
    await user.type(name, "Most of the way");
    await user.click(screen.getByRole("button", { name: "Save" }));

    await expect
      .poll(() => posts.last())
      .toMatchObject({
        intent: "update",
        name: "Most of the way",
        date: "2026-08-01",
      });
  });

  it("changes nothing of an archived milestone", async () => {
    show({ ...HALF_WAY, archived: true });

    expect(await screen.findByLabelText("Name")).toBeDisabled();
  });

  itExplainsLoadErrors(page, {
    path: PATH,
    pattern: PATTERN,
    notFound: "Could not find milestone #m1!",
    error: "There was an error loading milestone #m1! Please try again!",
  });
});
