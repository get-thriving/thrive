import { screen } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";

import { apiClient } from "#/core/testing/fake-api-client";
import { loaderArgs } from "#/core/testing/route-args";
import { renderRoute } from "#/core/testing/render";
import { itExplainsLoadErrors } from "#/core/testing/route-page";
import { withSummaries } from "#/core/testing/route-cases";
import { aTag } from "#/core/common/sub/tags/testing/tag";
import { aMilestone, anAspect } from "#/core/apps/life_plan/testing/life-plan";
import * as page from "#/core/apps/life_plan/routes/life-plan/milestones";

vi.mock(
  "#/core/infra/api-clients.server",
  () => import("#/core/testing/fake-api-clients-server"),
);

describe("the milestones page", () => {
  it("loads the milestones and the tags", async () => {
    withSummaries([], { aspects: [{ ref_id: "2" }] });
    apiClient.lifePlan.milestoneFind.mockResolvedValue({
      entries: [{ milestone: { ref_id: "5" } }],
    } as never);
    apiClient.tags.tagFind.mockResolvedValue({
      tags: [{ ref_id: "t" }],
    } as never);

    expect(
      await page.loader(loaderArgs("/app/workspace/apps/life-plan/milestones")),
    ).toMatchObject({
      entries: [{ milestone: { ref_id: "5" } }],
      allTags: [{ ref_id: "t" }],
    });
  });
});

describe("the milestones page, shown", () => {
  const PATH = "/app/workspace/apps/life-plan/milestones";
  const TAG = aTag("t", "Focus");

  function show(
    path = PATH,
    entries: object[] = [
      {
        milestone: aMilestone("m1", "First race", "2", "2026-09-01"),
        tags: [TAG],
      },
      { milestone: aMilestone("m2", "Launch", "2", "2026-10-01"), tags: [] },
    ],
  ) {
    renderRoute(page, {
      path,
      pattern: "/app/workspace/apps/life-plan/milestones",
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

  it("lists the milestones, with their tags", async () => {
    show();

    expect(await screen.findByText("First race")).toBeTruthy();
    expect(screen.getByText("Launch")).toBeTruthy();
    expect(screen.getByText(/Focus/u)).toBeTruthy();
  });

  it("shows only the milestones with the tags picked", async () => {
    show(`${PATH}?life-plan-milestones[tags]=t`);

    expect(await screen.findByText("First race")).toBeTruthy();
    expect(screen.queryByText("Launch")).toBeNull();
  });

  it("says to make one when there are none", async () => {
    show(PATH, []);

    expect(
      await screen.findByText(
        "There are no milestones to show. You can create a new milestone.",
      ),
    ).toBeTruthy();
  });

  itExplainsLoadErrors(page, {
    path: PATH,
    error: "There was an error loading the milestones! Please try again!",
  });
});
