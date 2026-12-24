import { screen, waitFor } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";
import {
  RecurringTaskPeriod,
  TimePlanActivityFeasability,
  TimePlanActivityKind,
  WorkspaceFeature,
} from "@jupiter/webapi-client";

import { makeApiError, validationErrorBody } from "#/core/testing/api-error";
import { apiClient } from "#/core/testing/fake-api-client";
import { actionArgs, loaderArgs } from "#/core/testing/route-args";
import { expectPost, withSummaries } from "#/core/testing/route-cases";
import {
  aBigPlan,
  someBigPlanStats,
} from "#/core/apps/big_plans/testing/big-plan";
import { anActivity } from "#/core/apps/time_plans/testing/activity";
import { field } from "#/core/apps/time_plans/testing/task-picker-page";
import { aTimePlan } from "#/core/apps/time_plans/testing/time-plan";
import { ASPECTS } from "#/core/apps/time_plans/testing/plan-world";
import { renderRoute } from "#/core/testing/render";
import { aWorkspace } from "#/core/workspaces/testing/workspace";
import * as page from "#/core/apps/time_plans/routes/time-plans/$id/add-from-current-big-plans";

vi.mock(
  "#/core/infra/api-clients.server",
  () => import("#/core/testing/fake-api-clients-server"),
);

const PARAMS = { id: "tp" };
const PICK = {
  kind: TimePlanActivityKind.FINISH,
  feasability: TimePlanActivityFeasability.MUST_DO,
};

function withTimePlan(period = RecurringTaskPeriod.WEEKLY, extra = {}) {
  apiClient.timePlans.timePlanLoad.mockResolvedValue({
    time_plan: { ref_id: "tp", period },
    activities: [{ ref_id: "a" }],
    ...extra,
  } as never);
}

const PATH =
  "/app/workspace/apps/time-plans/tp/add-from-current-big-plans?time-plan%5Bview%5D=calendar";

describe("adding the current big plans to a time plan", () => {
  it("loads the plan, the big plans and the aspects", async () => {
    withSummaries([], { aspects: [{ ref_id: "1" }] });
    withTimePlan();
    apiClient.bigPlans.bigPlanFind.mockResolvedValue({
      entries: [{ ref_id: "e" }],
    } as never);

    expect(await page.loader(loaderArgs(PATH, PARAMS))).toEqual({
      allAspects: [{ ref_id: "1" }],
      timePlan: { ref_id: "tp", period: RecurringTaskPeriod.WEEKLY },
      activities: [{ ref_id: "a" }],
      bigPlans: [{ ref_id: "e" }],
    });
  });

  it("loads no aspects without the life plan", async () => {
    withSummaries([], { aspects: null });
    withTimePlan();
    apiClient.bigPlans.bigPlanFind.mockResolvedValue({ entries: [] } as never);

    expect(await page.loader(loaderArgs(PATH, PARAMS))).toMatchObject({
      allAspects: undefined,
    });
  });

  it("is not found for a plan that is not there", async () => {
    withSummaries();
    apiClient.timePlans.timePlanLoad.mockRejectedValue(makeApiError(404));
    apiClient.bigPlans.bigPlanFind.mockResolvedValue({ entries: [] } as never);

    await expect(page.loader(loaderArgs(PATH, PARAMS))).rejects.toMatchObject({
      status: 404,
    });
  });

  it.each([
    ["add", false],
    ["add-and-override", true],
  ])("does %s, overriding the dates: %s", async (intent, override) => {
    await expectPost(page.action, {
      path: PATH,
      params: PARAMS,
      form: { intent, targetBigPlanRefIds: "x,y", ...PICK },
      calls: "timePlans.timePlanAssociateWithBigPlans",
      with: {
        ref_id: "tp",
        big_plan_ref_ids: ["x", "y"],
        override_existing_dates: override,
        ...PICK,
      },
      to: "/app/workspace/apps/time-plans/tp?time-plan%5Bview%5D=calendar",
    });
  });

  it("adds none when none are picked", async () => {
    await expectPost(page.action, {
      path: PATH,
      params: PARAMS,
      form: { intent: "add", targetBigPlanRefIds: "", ...PICK },
      calls: "timePlans.timePlanAssociateWithBigPlans",
      with: expect.objectContaining({ big_plan_ref_ids: [] }),
      to: "/app/workspace/apps/time-plans/tp?time-plan%5Bview%5D=calendar",
    });
  });

  it("shows what the WebAPI refused", async () => {
    apiClient.timePlans.timePlanAssociateWithBigPlans.mockRejectedValue(
      makeApiError(422, validationErrorBody("ref_id", "Not allowed")),
    );

    expect(
      await page.action(
        actionArgs(
          PATH,
          { intent: "add", targetBigPlanRefIds: "x", ...PICK },
          PARAMS,
        ),
      ),
    ).toMatchObject({
      theType: "some-error-no-data",
    });
  });
});

// Move house is of Work, Run a marathon of Health, and Paint the shed, of
// Work too, is in the plan already.
const MOVE = aBigPlan("1", "Move house", { aspect_ref_id: "3" as never });
const MARATHON = aBigPlan("2", "Run a marathon", {
  aspect_ref_id: "2" as never,
});
const SHED = aBigPlan("3", "Paint the shed", { aspect_ref_id: "3" as never });

function anEntry(bigPlan: ReturnType<typeof aBigPlan>, withMilestones = true) {
  return {
    big_plan: bigPlan,
    aspect: ASPECTS.find((aspect) => aspect.ref_id === bigPlan.aspect_ref_id),
    milestones: withMilestones ? [] : null,
    stats: someBigPlanStats(bigPlan.ref_id, 2, 1),
  };
}

function show(
  options: {
    archived?: boolean;
    phone?: boolean;
    lifePlan?: boolean;
  } = {},
) {
  return renderRoute(page, {
    path: PATH,
    pattern: "/app/workspace/apps/time-plans/:id/add-from-current-big-plans",
    phone: options.phone,
    topLevelInfo:
      options.lifePlan === false
        ? { workspace: aWorkspace([WorkspaceFeature.LIFE_PLAN]) }
        : {},
    loaderData: {
      allAspects: options.lifePlan === false ? undefined : ASPECTS,
      timePlan: aTimePlan("tp", { archived: options.archived ?? false }),
      activities: [anActivity("a", "BigPlan:std:3")],
      bigPlans: [anEntry(MOVE), anEntry(MARATHON, false), anEntry(SHED)],
    },
  });
}

async function view(user: ReturnType<typeof show>["user"], name: string) {
  await user.click(await screen.findByRole("combobox", { name: "View" }));
  await user.click(screen.getByRole("option", { name }));
  await waitFor(() =>
    expect(screen.queryByRole("columnheader", { name: "Range" }) === null).toBe(
      name.startsWith("List"),
    ),
  );
}

describe("the page", () => {
  it("shows the big plans not in the plan on a timeline, by aspect", async () => {
    show();

    expect(await screen.findByText("Move house")).toBeTruthy();
    expect(screen.getByText("Run a marathon")).toBeTruthy();
    expect(screen.queryByText("Paint the shed")).toBeNull();
    expect(screen.getByText("Life / Work")).toBeTruthy();
    expect(screen.getByText("Life / Health")).toBeTruthy();
  });

  it("shows them on one timeline without the life plan", async () => {
    show({ lifePlan: false });

    expect(await screen.findByText("Move house")).toBeTruthy();
    expect(screen.queryByText("Life / Work")).toBeNull();
  });

  it.each(["List Merged", "List By Aspect", "Timeline Merged"])(
    "lists them as %s, when asked",
    async (name) => {
      const { user } = show();

      await view(user, name);

      expect(await screen.findByText("Move house")).toBeTruthy();
      expect(screen.getByText("Run a marathon")).toBeTruthy();
      expect(screen.queryByText("Paint the shed")).toBeNull();
    },
  );

  it.each([
    "List Merged",
    "List By Aspect",
    "Timeline Merged",
    "Timeline By Aspect",
  ])("picks the big plans to add as %s, and unpicks them", async (name) => {
    const { user } = show();
    if (name !== "Timeline By Aspect") {
      await view(user, name);
    }

    await user.click(await screen.findByText("Move house"));
    expect(field("targetBigPlanRefIds")).toHaveValue("1");
    await user.click(screen.getByText("Move house"));
    expect(field("targetBigPlanRefIds")).toHaveValue("");
  });

  it("shows the timeline small on a phone, and picks from it", async () => {
    const { user } = show({ phone: true });

    const line = await screen.findByText("[0%] Move house");
    await user.click(line.closest("[data-strata-item]")!);
    expect(field("targetBigPlanRefIds")).toHaveValue("1");
  });

  it("adds them as nice to haves to finish, and goes back to the plan", async () => {
    show();

    expect(await screen.findByRole("button", { name: "Add" })).toBeEnabled();
    expect(
      screen.getByRole("button", { name: "Add And Override Dates" }),
    ).toBeEnabled();
    expect(field("kind")).toHaveValue(TimePlanActivityKind.FINISH);
    expect(field("feasability")).toHaveValue(
      TimePlanActivityFeasability.NICE_TO_HAVE,
    );
    expect(
      screen.getByRole("link", { name: "Close" }).getAttribute("href"),
    ).toBe("/app/workspace/apps/time-plans/tp?time-plan%5Bview%5D=calendar");
  });

  it("changes nothing in an archived plan", async () => {
    show({ archived: true });

    expect(await screen.findByRole("button", { name: "Add" })).toBeDisabled();
  });

  it.each([
    [404, "Could not find time plan #tp!"],
    [500, "There was an error loading time plan #tp! Please try again!"],
  ])("says so when the plan fails with %i", async (status, message) => {
    renderRoute(page, {
      path: PATH,
      pattern: "/app/workspace/apps/time-plans/:id/add-from-current-big-plans",
      loader: () => {
        throw new Response("", { status });
      },
    });

    expect(await screen.findByText(message)).toBeTruthy();
  });
});
