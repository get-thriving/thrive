import { screen } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";

import { makeApiError } from "#/core/testing/api-error";
import { apiClient } from "#/core/testing/fake-api-client";
import { loaderArgs } from "#/core/testing/route-args";
import * as page from "#/core/apps/time_plans/routes/time-plans/$id/new-big-plan-inbox-task";
import { aBigPlan } from "#/core/apps/big_plans/testing/big-plan";
import { describeCreateInPlanPage } from "#/core/apps/time_plans/testing/create-in-plan-page";
import { inAPlan } from "#/core/apps/time_plans/testing/in-a-plan";
import { aTimePlan } from "#/core/apps/time_plans/testing/time-plan";
import { renderRoute } from "#/core/testing/render";

vi.mock(
  "#/core/infra/api-clients.server",
  () => import("#/core/testing/fake-api-clients-server"),
);

const PATH =
  "/app/workspace/apps/time-plans/tp/new-big-plan-inbox-task?bigPlanRefId=b&parentActivityRefId=a";

describe("the page that makes a task of a big plan from a time plan", () => {
  it("loads the time plan and the big plan", async () => {
    apiClient.timePlans.timePlanLoad.mockResolvedValue({
      time_plan: { ref_id: "tp" },
    } as never);
    apiClient.bigPlans.bigPlanLoad.mockResolvedValue({
      big_plan: { ref_id: "b" },
    } as never);

    expect(await page.loader(loaderArgs(PATH, { id: "tp" }))).toEqual({
      bigPlan: { ref_id: "b" },
      timePlan: { ref_id: "tp" },
    });
  });

  it("is not found for a big plan that is not there", async () => {
    apiClient.timePlans.timePlanLoad.mockResolvedValue({
      time_plan: { ref_id: "tp" },
    } as never);
    apiClient.bigPlans.bigPlanLoad.mockRejectedValue(makeApiError(404));

    await expect(
      page.loader(loaderArgs(PATH, { id: "tp" })),
    ).rejects.toMatchObject({
      status: 404,
    });
  });

  it("needs the big plan and the activity it goes under", async () => {
    await expect(
      page.loader(
        loaderArgs(
          "/app/workspace/apps/time-plans/tp/new-big-plan-inbox-task",
          { id: "tp" },
        ),
      ),
    ).rejects.toMatchObject({ status: 400 });
  });
});

const LOADED = {
  bigPlan: aBigPlan("b", "Move house"),
  timePlan: aTimePlan("tp"),
};

describeCreateInPlanPage({
  page,
  path: "new-big-plan-inbox-task",
  label: "New big plan inbox task",
  loaderData: LOADED,
  error: "There was an error creating the inbox task! Please try again!",
});

describe("the page, opened from an activity", () => {
  it("goes back to the activity", async () => {
    renderRoute(page, {
      path: PATH,
      pattern: "/app/workspace/apps/time-plans/:id/new-big-plan-inbox-task",
      loaderData: LOADED,
      wrapper: inAPlan(),
    });

    expect(
      await screen.findByRole("button", { name: "New big plan inbox task" }),
    ).toBeTruthy();
    expect(
      screen.getByRole("link", { name: "Close" }).getAttribute("href"),
    ).toBe("/app/workspace/apps/time-plans/tp/a");
  });
});
