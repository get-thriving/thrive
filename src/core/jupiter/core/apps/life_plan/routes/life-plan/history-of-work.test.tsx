import { screen } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";
import type { ADate, EntityId, Timestamp } from "@jupiter/webapi-client";
import { WorkspaceFeature } from "@jupiter/webapi-client";

import { apiClient } from "#/core/testing/fake-api-client";
import { loaderArgs } from "#/core/testing/route-args";
import { renderRoute } from "#/core/testing/render";
import { itExplainsLoadErrors } from "#/core/testing/route-page";
import { withSummaries } from "#/core/testing/route-cases";
import { aBigPlan } from "#/core/apps/big_plans/testing/big-plan";
import { aChore } from "#/core/apps/chores/testing/chore";
import { aHabit } from "#/core/apps/habits/testing/habit";
import { aGoal, anAspect } from "#/core/apps/life_plan/testing/life-plan";
import {
  anInitiative,
  anInitiativeFound,
} from "#/core/apps/initiatives/testing/initiative";
import * as page from "#/core/apps/life_plan/routes/life-plan/history-of-work";

vi.mock(
  "#/core/infra/api-clients.server",
  () => import("#/core/testing/fake-api-clients-server"),
);

const PATH = "/app/workspace/apps/life-plan/history-of-work";

function withWork() {
  apiClient.initiatives.initiativeFind.mockResolvedValue({
    entries: [{ initiative: { ref_id: "i" } }],
  } as never);
  apiClient.bigPlans.bigPlanFind.mockResolvedValue({
    entries: [{ big_plan: { ref_id: "b" } }],
  } as never);
  apiClient.habits.habitFind.mockResolvedValue({
    entries: [{ habit: { ref_id: "h" } }],
  } as never);
  apiClient.chores.choreFind.mockResolvedValue({
    entries: [{ chore: { ref_id: "c" } }],
  } as never);
}

describe("the history of work page", () => {
  it("loads the initiatives, big plans, habits and chores with the life plan", async () => {
    withSummaries([], { aspects: [{ ref_id: "1" }], goals: [{ ref_id: "g" }] });
    withWork();

    expect(await page.loader(loaderArgs(PATH))).toEqual({
      aspects: [{ ref_id: "1" }],
      goals: [{ ref_id: "g" }],
      initiativeEntries: [{ initiative: { ref_id: "i" } }],
      bigPlanEntries: [{ big_plan: { ref_id: "b" } }],
      habitEntries: [{ habit: { ref_id: "h" } }],
      choreEntries: [{ chore: { ref_id: "c" } }],
    });
  });

  it("asks only for the work the workspace has on", async () => {
    withSummaries([
      WorkspaceFeature.INITIATIVES,
      WorkspaceFeature.BIG_PLANS,
      WorkspaceFeature.HABITS,
      WorkspaceFeature.CHORES,
    ]);
    withWork();

    expect(await page.loader(loaderArgs(PATH))).toMatchObject({
      initiativeEntries: [],
      bigPlanEntries: [],
      habitEntries: [],
      choreEntries: [],
    });
    expect(apiClient.initiatives.initiativeFind).not.toHaveBeenCalled();
    expect(apiClient.bigPlans.bigPlanFind).not.toHaveBeenCalled();
    expect(apiClient.habits.habitFind).not.toHaveBeenCalled();
    expect(apiClient.chores.choreFind).not.toHaveBeenCalled();
  });
});

describe("the history of work page, shown", () => {
  const ASPECTS = [
    anAspect("1", "Life", null, ["2"]),
    anAspect("2", "Health", "1"),
  ];
  const GOALS = [
    aGoal("g1", "Run far", "2"),
    aGoal("g2", "A marathon", "2", "g1"),
    aGoal("g3", "Sleep well", "2"),
    aGoal("g4", "Rest more", "2"),
  ];

  function show(path = PATH) {
    renderRoute(page, {
      path,
      loaderData: {
        aspects: ASPECTS,
        goals: GOALS,
        initiativeEntries: [
          anInitiativeFound(
            anInitiative("i1", "Year of health", {
              aspect_ref_id: "2",
              goal_ref_id: "g1",
            }),
          ),
          anInitiativeFound(
            anInitiative("i2", "Year of sleep", {
              aspect_ref_id: "2",
              goal_ref_id: "g4",
            }),
          ),
        ],
        bigPlanEntries: [
          {
            big_plan: aBigPlan("b1", "Spring race", {
              aspect_ref_id: "2" as EntityId,
              goal_ref_id: "g2" as EntityId,
              working_time: "2025-03-01T09:00:00Z" as Timestamp,
            }),
          },
          {
            big_plan: aBigPlan("b2", "Autumn race", {
              aspect_ref_id: "2" as EntityId,
              goal_ref_id: "g2" as EntityId,
              actionable_date: "2026-09-01" as ADate,
            }),
          },
          { big_plan: aBigPlan("b3", "Tidy the garage") },
        ],
        habitEntries: [
          {
            habit: aHabit("h1", "Stretch", {
              aspect_ref_id: "2" as EntityId,
              goal_ref_id: "g1" as EntityId,
            }),
          },
          { habit: aHabit("h2", "Read") },
        ],
        choreEntries: [
          {
            chore: aChore("c1", "Oil the bike", {
              aspect_ref_id: "2" as EntityId,
              goal_ref_id: "g1" as EntityId,
            }),
          },
          { chore: aChore("c2", "Water the plants") },
        ],
      },
    });
  }

  it("groups the work by aspect, goal and year", async () => {
    show();

    expect(await screen.findByText("🎯 Run far")).toBeTruthy();
    expect(screen.getByText("🎯 Run far / A marathon")).toBeTruthy();
    expect(screen.queryByText("🎯 Sleep well")).toBeNull();
    expect(screen.getAllByText("🌍 Big Plans in 2026")).toHaveLength(2);
    expect(screen.getByText("🌍 Big Plans in 2025")).toBeTruthy();
    expect(
      screen.getByRole("link", { name: /Stretch/u }).getAttribute("href"),
    ).toBe("/app/workspace/apps/habits/habits/h1");
    expect(
      screen.getByRole("link", { name: /Oil the bike/u }).getAttribute("href"),
    ).toBe("/app/workspace/apps/chores/chores/c1");
    expect(
      screen.getByRole("link", { name: /Spring race/u }).getAttribute("href"),
    ).toBe("/app/workspace/apps/big-plans/b1");
    expect(screen.getAllByText("🚫 No Goal")).toHaveLength(2);
    expect(screen.getByText("Tidy the garage")).toBeTruthy();
    expect(screen.getByText("Read")).toBeTruthy();
    expect(screen.getByText("Water the plants")).toBeTruthy();
  });

  it("has the initiatives first, and a goal with nothing else", async () => {
    show();

    const initiative = await screen.findByRole("link", {
      name: /Year of health/u,
    });
    expect(initiative).toHaveAttribute(
      "href",
      "/app/workspace/apps/initiatives/i1",
    );
    expect(initiative).toHaveTextContent("Jan to Dec 2026");
    expect(
      initiative.compareDocumentPosition(
        screen.getByRole("link", { name: /Stretch/u }),
      ),
    ).toBe(Node.DOCUMENT_POSITION_FOLLOWING);
    expect(screen.getByText("🎯 Rest more")).toBeTruthy();
  });

  it("shows only the work with a goal", async () => {
    show(`${PATH}?life-plan-history-of-work[goals]=with-goal`);

    expect(await screen.findByText("🎯 Run far")).toBeTruthy();
    expect(screen.queryByText("🚫 No Goal")).toBeNull();
  });

  it("shows only the work under no goal", async () => {
    show(`${PATH}?life-plan-history-of-work[goals]=no-goal`);

    expect(await screen.findByText("Tidy the garage")).toBeTruthy();
    expect(screen.queryByText("🎯 Run far")).toBeNull();
  });

  itExplainsLoadErrors(page, {
    path: PATH,
    notFound: "Could not find the history of work!",
    error: "There was an error loading the history of work! Please try again!",
  });
});
