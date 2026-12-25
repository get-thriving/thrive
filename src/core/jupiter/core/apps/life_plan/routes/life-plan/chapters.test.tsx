import { screen } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";

import { apiClient } from "#/core/testing/fake-api-client";
import { loaderArgs } from "#/core/testing/route-args";
import { renderRoute } from "#/core/testing/render";
import { itExplainsLoadErrors } from "#/core/testing/route-page";
import { withSummaries } from "#/core/testing/route-cases";
import { aTag } from "#/core/common/sub/tags/testing/tag";
import {
  aChapter,
  aLifePlan,
  anAspect,
} from "#/core/apps/life_plan/testing/life-plan";
import * as page from "#/core/apps/life_plan/routes/life-plan/chapters";

vi.mock(
  "#/core/infra/api-clients.server",
  () => import("#/core/testing/fake-api-clients-server"),
);

describe("the chapters page", () => {
  it("loads the chapters and the tags", async () => {
    withSummaries([], { aspects: [{ ref_id: "2" }] });
    apiClient.lifePlan.chapterFind.mockResolvedValue({
      entries: [{ chapter: { ref_id: "5" } }],
    } as never);
    apiClient.tags.tagFind.mockResolvedValue({
      tags: [{ ref_id: "t" }],
    } as never);

    expect(
      await page.loader(loaderArgs("/app/workspace/apps/life-plan/chapters")),
    ).toMatchObject({
      entries: [{ chapter: { ref_id: "5" } }],
      allTags: [{ ref_id: "t" }],
    });
  });
});

describe("the chapters page, shown", () => {
  const PATH = "/app/workspace/apps/life-plan/chapters";
  const TAG = aTag("t", "Focus");

  function show(
    path = PATH,
    entries: object[] = [
      {
        chapter: aChapter(
          "c1",
          "Running years",
          "2",
          "absolute-year 2020",
          "present",
        ),
        tags: [TAG],
      },
      {
        chapter: aChapter(
          "c2",
          "School",
          "2",
          "absolute-year 2000",
          "absolute-year 2008",
        ),
        tags: [],
      },
    ],
  ) {
    renderRoute(page, {
      path,
      pattern: "/app/workspace/apps/life-plan/chapters",
      loaderData: {
        lifePlan: aLifePlan(),
        allMilestones: [],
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

  it("lists the chapters, with their tags", async () => {
    show();

    expect(await screen.findByText("Running years")).toBeTruthy();
    expect(screen.getByText("School")).toBeTruthy();
    expect(screen.getByText(/Focus/u)).toBeTruthy();
  });

  it("shows only the chapters with the tags picked", async () => {
    show(`${PATH}?life-plan-chapters[tags]=t`);

    expect(await screen.findByText("Running years")).toBeTruthy();
    expect(screen.queryByText("School")).toBeNull();
  });

  it("says to make one when there are none", async () => {
    show(PATH, []);

    expect(
      await screen.findByText(
        "There are no chapters to show. You can create a new chapter.",
      ),
    ).toBeTruthy();
  });

  itExplainsLoadErrors(page, {
    path: PATH,
    error: "There was an error loading the chapters! Please try again!",
  });
});
