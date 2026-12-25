import { screen } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";

import { apiClient } from "#/core/testing/fake-api-client";
import { loaderArgs } from "#/core/testing/route-args";
import { renderRoute } from "#/core/testing/render";
import { itExplainsLoadErrors } from "#/core/testing/route-page";
import { withSummaries } from "#/core/testing/route-cases";
import { aTag } from "#/core/common/sub/tags/testing/tag";
import { aGoal, anAspect } from "#/core/apps/life_plan/testing/life-plan";
import * as page from "#/core/apps/life_plan/routes/life-plan/goals";

vi.mock(
  "#/core/infra/api-clients.server",
  () => import("#/core/testing/fake-api-clients-server"),
);

describe("the goals page", () => {
  it("loads the goals and the tags", async () => {
    withSummaries([], { aspects: [{ ref_id: "2" }] });
    apiClient.lifePlan.goalFind.mockResolvedValue({
      entries: [{ goal: { ref_id: "5" } }],
    } as never);
    apiClient.tags.tagFind.mockResolvedValue({
      tags: [{ ref_id: "t" }],
    } as never);

    expect(
      await page.loader(loaderArgs("/app/workspace/apps/life-plan/goals")),
    ).toMatchObject({
      entries: [{ goal: { ref_id: "5" } }],
      allTags: [{ ref_id: "t" }],
    });
  });
});

describe("the goals page, shown", () => {
  const PATH = "/app/workspace/apps/life-plan/goals";
  const TAG = aTag("t", "Focus");

  function show(
    path = PATH,
    entries: object[] = [
      { goal: aGoal("g1", "Run a marathon", "2"), tags: [TAG] },
      { goal: aGoal("g2", "Ship it", "2"), tags: [] },
    ],
  ) {
    renderRoute(page, {
      path,
      pattern: "/app/workspace/apps/life-plan/goals",
      loaderData: {
        allAspects: [
          anAspect("1", "Life", null, ["2", "3"]),
          anAspect("2", "Health", "1"),
          anAspect("3", "Work", "1"),
        ],
        entries,
        allTags: [TAG],
      },
    });
  }

  it("lists the goals, with their tags", async () => {
    show();

    expect(await screen.findByText("Run a marathon")).toBeTruthy();
    expect(screen.getByText("Ship it")).toBeTruthy();
    expect(screen.getByText(/Focus/u)).toBeTruthy();
  });

  it("shows only the goals with the tags picked", async () => {
    show(`${PATH}?life-plan-goals[tags]=t`);

    expect(await screen.findByText("Run a marathon")).toBeTruthy();
    expect(screen.queryByText("Ship it")).toBeNull();
  });

  it("says to make one when there are none", async () => {
    show(PATH, []);

    expect(
      await screen.findByText(
        "There are no goals to show. You can create a new goal.",
      ),
    ).toBeTruthy();
  });

  itExplainsLoadErrors(page, {
    path: PATH,
    error: "There was an error loading the goals! Please try again!",
  });
});
