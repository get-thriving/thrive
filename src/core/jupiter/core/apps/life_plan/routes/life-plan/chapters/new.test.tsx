import { screen } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";

import { makeApiError, validationErrorBody } from "#/core/testing/api-error";
import { apiClient } from "#/core/testing/fake-api-client";
import { actionArgs, loaderArgs } from "#/core/testing/route-args";
import { renderRoute } from "#/core/testing/render";
import { itExplainsLoadErrors, recordPosts } from "#/core/testing/route-page";
import {
  expectPost,
  locationOf,
  withSummaries,
} from "#/core/testing/route-cases";
import { CREATE_AND_ANOTHER_INTENT } from "#/core/infra/create-and-another";
import { aLifePlan, anAspect } from "#/core/apps/life_plan/testing/life-plan";
import * as page from "#/core/apps/life_plan/routes/life-plan/chapters/new";

vi.mock(
  "#/core/infra/api-clients.server",
  () => import("#/core/testing/fake-api-clients-server"),
);

const PATH = "/app/workspace/apps/life-plan/chapters/new";
const FORM = {
  name: "University",
  aspect: "2",
  startDate: "2026-09-01",
  endDate: "2030-06-30",
};

describe("the new chapter page", () => {
  it("loads the aspects to put it under", async () => {
    withSummaries([], {
      root_aspect: { ref_id: "1" },
      aspects: [{ ref_id: "1" }, { ref_id: "2" }],
    });

    expect(await page.loader(loaderArgs(PATH))).toMatchObject({
      allAspects: [{ ref_id: "1" }, { ref_id: "2" }],
    });
  });

  it("makes the chapter and opens it", async () => {
    await expectPost(page.action, {
      path: PATH,
      form: FORM,
      calls: "lifePlan.chapterCreate",
      with: {
        name: "University",
        aspect_ref_id: "2",
        start_date: "2026-09-01",
        end_date: "2030-06-30",
      },
      returns: { new_chapter: { ref_id: "9" } },
      to: "/app/workspace/apps/life-plan/chapters/9",
    });
  });

  it("comes back to make another", async () => {
    apiClient.lifePlan.chapterCreate.mockResolvedValue({
      new_chapter: { ref_id: "9" },
    } as never);

    const result = await page.action(
      actionArgs(PATH, { ...FORM, intent: CREATE_AND_ANOTHER_INTENT }),
    );

    expect(locationOf(result)).toMatch(/chapters\/new\?/u);
  });

  it("shows what the WebAPI refused", async () => {
    apiClient.lifePlan.chapterCreate.mockRejectedValue(
      makeApiError(422, validationErrorBody("name", "Too long")),
    );

    expect(await page.action(actionArgs(PATH, FORM))).toMatchObject({
      theType: "some-error-no-data",
    });
  });
});

describe("the new chapter page, shown", () => {
  const LOADED = {
    lifePlan: aLifePlan(),
    allMilestones: [],
    rootAspect: anAspect("1", "Life", null),
    allAspects: [
      anAspect("1", "Life", null, ["2"]),
      anAspect("2", "Health", "1"),
    ],
  };

  it("posts the chapter to make, under what it starts from", async () => {
    const posts = recordPosts();
    const { user } = renderRoute(page, {
      path: PATH,
      loaderData: LOADED,
      action: posts.action,
    });

    await user.type(await screen.findByLabelText("Name"), "Fresh");
    await user.click(screen.getByRole("button", { name: "Create" }));

    await expect
      .poll(() => posts.last())
      .toMatchObject({ intent: "create", name: "Fresh", aspect: "1" });
  });

  it("says what is wrong with what was filled in", async () => {
    const { user } = renderRoute(page, {
      path: PATH,
      loaderData: LOADED,
      action: recordPosts({
        theType: "some-error-no-data",
        globalError: "Something is off.",
        fieldErrors: {},
      }).action,
    });

    await user.click(await screen.findByRole("button", { name: "Create" }));

    expect(await screen.findByText("Something is off.")).toBeTruthy();
  });

  it("starts at the name, and makes the chapter and the next one on Enter", async () => {
    const posts = recordPosts();
    const { user } = renderRoute(page, {
      path: PATH,
      loaderData: LOADED,
      action: posts.action,
    });

    const name = await screen.findByRole("textbox", { name: "Name" });
    expect(name).toHaveFocus();
    expect(
      screen.getByText("↵ creates and starts the next · ⌘↵ creates and opens"),
    ).toBeTruthy();
    await user.type(name, "Fresh{Enter}");

    await expect
      .poll(() => posts.last())
      .toMatchObject({ intent: "create-and-another", name: "Fresh" });
  });

  itExplainsLoadErrors(page, {
    path: PATH,
    notFound: "Could not find the chapter!",
    error: "There was an error creating the chapter! Please try again!",
  });
});
