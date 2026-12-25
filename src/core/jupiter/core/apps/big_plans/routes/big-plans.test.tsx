import { screen } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";
import type { ADate, BigPlan, EntityId } from "@jupiter/webapi-client";
import { WorkspaceFeature } from "@jupiter/webapi-client";

import { apiClient } from "#/core/testing/fake-api-client";
import { loaderArgs } from "#/core/testing/route-args";
import { renderRoute } from "#/core/testing/render";
import { itExplainsLoadErrors } from "#/core/testing/route-page";
import { noTagsOrContacts, withSummaries } from "#/core/testing/route-cases";
import {
  aBigPlan,
  someBigPlanStats,
} from "#/core/apps/big_plans/testing/big-plan";
import { aGoal, anAspect } from "#/core/apps/life_plan/testing/life-plan";
import { aTag } from "#/core/common/sub/tags/testing/tag";
import { aWorkspace } from "#/core/workspaces/testing/workspace";
import * as page from "#/core/apps/big_plans/routes/big-plans";

vi.mock(
  "#/core/infra/api-clients.server",
  () => import("#/core/testing/fake-api-clients-server"),
);

describe("the big plans page", () => {
  it("loads the big plans and the aspects", async () => {
    withSummaries([], { aspects: [{ ref_id: "a" }] });
    noTagsOrContacts();
    apiClient.bigPlans.bigPlanFind.mockResolvedValue({
      entries: [{ big_plan: { ref_id: "3" } }],
    } as never);

    expect(
      await page.loader(loaderArgs("/app/workspace/apps/big-plans")),
    ).toEqual({
      bigPlans: [{ big_plan: { ref_id: "3" } }],
      allAspects: [{ ref_id: "a" }],
      allTags: [],
      allContacts: [],
    });
  });

  it("has no aspects without a life plan", async () => {
    withSummaries([], { aspects: null });
    noTagsOrContacts();
    apiClient.bigPlans.bigPlanFind.mockResolvedValue({ entries: [] } as never);

    expect(
      (await page.loader(loaderArgs("/app/workspace/apps/big-plans")))
        .allAspects,
    ).toBeUndefined();
  });
});

describe("the big plans page, shown", () => {
  const PATH = "/app/workspace/apps/big-plans";
  const ME = { ref_id: "1", name: "Ada" };
  const LIFE = anAspect("1", "Life", null, ["2", "3"]);
  const HEALTH = anAspect("2", "Health", "1");
  const FIT = aGoal("g1", "Get fit", "2");
  const STRONG = aGoal("g2", "Get strong", "2");
  const TAG = aTag("t", "Focus");
  const CONTACT = { ref_id: "c", name: "Grace" };

  const MARATHON = aBigPlan("b1", "Marathon", {
    aspect_ref_id: "2" as EntityId,
    goal_ref_id: "g1" as EntityId,
    actionable_date: "2026-03-01" as ADate,
    due_date: "2026-10-01" as ADate,
  });
  const MOVE = aBigPlan("b2", "Move house", {
    actionable_date: "2026-05-01" as ADate,
    due_date: "2026-08-01" as ADate,
  });
  const LIFT = aBigPlan("b4", "Lift", {
    aspect_ref_id: "2" as EntityId,
    goal_ref_id: "g2" as EntityId,
  });
  const GARDEN = aBigPlan("b3", "Their garden", {
    aspect_ref_id: "9" as EntityId,
    actionable_date: "2026-04-01" as ADate,
    due_date: "2026-09-01" as ADate,
  });

  function entry(bigPlan: BigPlan, rest: object): Record<string, unknown> {
    return {
      big_plan: bigPlan,
      milestones: [],
      stats: someBigPlanStats(bigPlan.ref_id, 2, 1),
      tags: [],
      contacts: [],
      owner: ME,
      ...rest,
    };
  }

  const ENTRIES = [
    entry(MARATHON, { aspect: HEALTH, goal: FIT, tags: [TAG] }),
    entry(MOVE, { aspect: LIFE }),
    entry(LIFT, { aspect: HEALTH, goal: STRONG }),
    entry(GARDEN, {
      aspect: { ref_id: "9", name: "Shared" },
      contacts: [CONTACT],
      owner: { ref_id: "2", name: "Grace" },
    }),
  ];

  function show(
    options: {
      path?: string;
      phone?: boolean;
      bigPlans?: object[];
      without?: WorkspaceFeature[];
    } = {},
  ) {
    return renderRoute(page, {
      path: options.path ?? PATH,
      pattern: PATH,
      phone: options.phone,
      loaderData: {
        bigPlans: options.bigPlans ?? ENTRIES,
        allAspects: [LIFE, HEALTH, anAspect("3", "Money", "1")],
        allTags: [TAG],
        allContacts: [CONTACT],
      },
      topLevelInfo:
        options.without === undefined
          ? {}
          : { workspace: aWorkspace(options.without) },
    });
  }

  const at = (view: string) => `${PATH}?big-plans[view]=${view}`;

  it("lays the big plans out on a timeline, by aspect", async () => {
    show();

    expect(await screen.findByText("Life / Health")).toBeTruthy();
    expect(screen.getByText("Life")).toBeTruthy();
    expect(screen.getByText("Shared")).toBeTruthy();
    expect(
      screen.getByRole("link", { name: /Marathon/u }).getAttribute("href"),
    ).toBe("/app/workspace/apps/big-plans/b1");
    expect(screen.queryByText("Get fit")).toBeNull();
  });

  it.each([
    ["timeline-by-aspect-and-goal", true, true],
    ["timeline-by-aspect", true, false],
    ["timeline", false, false],
    ["list-by-aspect-and-goal", true, true],
    ["list-by-aspect", true, false],
    ["list", false, false],
  ])("lays the big plans out %s", async (view, byAspect, byGoal) => {
    show({ path: at(view) });

    expect(await screen.findByText(/Marathon/u)).toBeTruthy();
    expect(screen.getByText(/Move house/u)).toBeTruthy();
    expect(screen.queryByText("Life / Health") !== null).toBe(byAspect);
    expect(screen.queryByText("Get fit") !== null).toBe(byGoal);
    expect(screen.queryByText("Get strong") !== null).toBe(byGoal);
    expect(screen.queryByText("Life / Money")).toBeNull();
    expect(screen.queryAllByText("No Goal").length > 0).toBe(byGoal);
  });

  it("lays them out on a phone's timeline too", async () => {
    show({ phone: true, path: at("timeline-by-aspect-and-goal") });

    expect(await screen.findByText("Get fit")).toBeTruthy();
    expect(screen.getByText(/Marathon/u)).toBeTruthy();
  });

  it("keeps to a flat view when there is no life plan to group by", async () => {
    show({
      path: at("list-by-aspect-and-goal"),
      without: [WorkspaceFeature.LIFE_PLAN],
    });

    expect(await screen.findByText(/Marathon/u)).toBeTruthy();
    expect(screen.queryByText("Life / Health")).toBeNull();
    expect(screen.queryAllByText("No Goal")).toEqual([]);
  });

  it.each([
    ["tags", "t", /Marathon/u, /Move house/u],
    ["contacts", "c", /Their garden/u, /Marathon/u],
  ])(
    "shows only the big plans with the %s picked",
    async (filter, refId, shown, hidden) => {
      show({
        path: `${PATH}?big-plans[view]=list&big-plans[${filter}]=${refId}`,
      });

      expect(await screen.findByText(shown)).toBeTruthy();
      expect(screen.queryByText(hidden)).toBeNull();
    },
  );

  it("says to make one when there are none", async () => {
    show({ bigPlans: [] });

    expect(
      await screen.findByText(
        "There are no big plans to show. You can create a new big plan.",
      ),
    ).toBeTruthy();
  });

  itExplainsLoadErrors(page, {
    path: PATH,
    error: "There was an error loading the big plans! Please try again!",
  });
});
