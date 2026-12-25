import { screen } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";

import { apiClient } from "#/core/testing/fake-api-client";
import { loaderArgs } from "#/core/testing/route-args";
import { renderRoute } from "#/core/testing/render";
import { itExplainsLoadErrors } from "#/core/testing/route-page";
import { withSummaries } from "#/core/testing/route-cases";
import { aTag } from "#/core/common/sub/tags/testing/tag";
import { aLifePlan, anAspect } from "#/core/apps/life_plan/testing/life-plan";
import * as page from "#/core/apps/life_plan/routes/life-plan/aspects";

vi.mock(
  "#/core/infra/api-clients.server",
  () => import("#/core/testing/fake-api-clients-server"),
);

describe("the aspects page", () => {
  it("loads the aspects and the tags", async () => {
    withSummaries([], { aspects: [{ ref_id: "2" }] });
    apiClient.lifePlan.aspectFind.mockResolvedValue({
      entries: [{ aspect: { ref_id: "5" } }],
    } as never);
    apiClient.tags.tagFind.mockResolvedValue({
      tags: [{ ref_id: "t" }],
    } as never);

    expect(
      await page.loader(loaderArgs("/app/workspace/apps/life-plan/aspects")),
    ).toMatchObject({
      entries: [{ aspect: { ref_id: "5" } }],
      allTags: [{ ref_id: "t" }],
    });
  });
});

describe("the aspects page, shown", () => {
  const PATH = "/app/workspace/apps/life-plan/aspects";
  const TAG = aTag("t", "Focus");

  function show(
    path = PATH,
    entries: object[] = [
      { aspect: anAspect("1", "Life", null, ["2"]), tags: [] },
      { aspect: anAspect("2", "Health", "1"), tags: [TAG] },
    ],
  ) {
    renderRoute(page, {
      path,
      pattern: "/app/workspace/apps/life-plan/aspects",
      loaderData: { lifePlan: aLifePlan(), entries, allTags: [TAG] },
    });
  }

  it("lists the aspects, with their tags", async () => {
    show();

    expect(await screen.findByText("Health")).toBeTruthy();
    expect(screen.getByText("Life")).toBeTruthy();
    expect(screen.getByText(/Focus/u)).toBeTruthy();
  });

  it("shows only the aspects with the tags picked", async () => {
    show(`${PATH}?life-plan-aspects[tags]=t`);

    expect(await screen.findByText("Health")).toBeTruthy();
    expect(screen.queryByText("Life")).toBeNull();
  });

  it("says to make one when there are none", async () => {
    show(PATH, []);

    expect(
      await screen.findByText(
        "There are no aspects to show. You can create a new aspect.",
      ),
    ).toBeTruthy();
  });

  itExplainsLoadErrors(page, {
    path: PATH,
    error: "There was an error loading the aspects! Please try again!",
  });
});
