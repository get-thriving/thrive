import { screen } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";

import { makeApiError, validationErrorBody } from "#/core/testing/api-error";
import { apiClient } from "#/core/testing/fake-api-client";
import { actionArgs, loaderArgs } from "#/core/testing/route-args";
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

  it.each([
    [
      { row: "name", name: "Boxes packed" },
      {
        name: { should_change: true, value: "Boxes packed" },
        date: { should_change: false },
      },
    ],
    [
      { row: "date", date: "2026-07-02" },
      {
        name: { should_change: false },
        date: { should_change: true, value: "2026-07-02" },
      },
    ],
  ])("saves the row %o alone, and stays", async (row, changes) => {
    apiClient.bigPlans.bigPlanMilestoneUpdate.mockResolvedValue({
      updated_big_plan_milestone: { ref_id: "m1" },
    } as never);

    const result = await page.action(
      actionArgs(PATH, { intent: "row", ...row }, PARAMS),
    );

    expect(apiClient.bigPlans.bigPlanMilestoneUpdate).toHaveBeenCalledWith({
      ref_id: "m1",
      ...changes,
    });
    expect(result).toEqual({
      theType: "no-error-some-data",
      data: { updated_milestone: { ref_id: "m1" } },
    });
  });

  it("says what the WebAPI refused about a row", async () => {
    apiClient.bigPlans.bigPlanMilestoneUpdate.mockRejectedValue(
      makeApiError(422, validationErrorBody("date", "Past the big plan")),
    );

    expect(
      await page.action(
        actionArgs(
          PATH,
          { intent: "row", row: "date", date: "2030-01-01" },
          PARAMS,
        ),
      ),
    ).toMatchObject({ theType: "some-error-no-data" });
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

  it("shows the milestone, and saves its name as its row, with no Save", async () => {
    const { user, posts } = show();

    const name = await screen.findByRole("textbox", { name: "Name" });
    expect(name).toHaveValue("Half way");
    expect(screen.queryByRole("button", { name: "Save" })).toBeNull();
    await user.clear(name);
    await user.type(name, "Most of the way{Enter}");

    await expect
      .poll(() => posts.last())
      .toEqual({ intent: "row", row: "name", name: "Most of the way" });
  });

  it("holds an empty name", async () => {
    const { user, posts } = show();

    await user.clear(await screen.findByRole("textbox", { name: "Name" }));
    await user.keyboard("{Enter}");

    await expect
      .poll(() =>
        document
          .querySelector("[data-inline-row='name']")
          ?.getAttribute("data-inline-state"),
      )
      .toBe("held");
    expect(posts.all).toHaveLength(0);
  });

  it("changes nothing of an archived milestone", async () => {
    show({ ...HALF_WAY, archived: true });

    expect(await screen.findByRole("textbox", { name: "Name" })).toBeDisabled();
  });

  itExplainsLoadErrors(page, {
    path: PATH,
    pattern: PATTERN,
    notFound: "Could not find milestone #m1!",
    error: "There was an error loading milestone #m1! Please try again!",
  });
});
