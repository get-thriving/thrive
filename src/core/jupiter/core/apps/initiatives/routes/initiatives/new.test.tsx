import { screen } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";

import * as page from "#/core/apps/initiatives/routes/initiatives/new";
import { aLifePlan, anAspect } from "#/core/apps/life_plan/testing/life-plan";
import { CREATE_AND_ANOTHER_INTENT } from "#/core/infra/create-and-another";
import { makeApiError, validationErrorBody } from "#/core/testing/api-error";
import { apiClient } from "#/core/testing/fake-api-client";
import { renderRoute } from "#/core/testing/render";
import { actionArgs, loaderArgs } from "#/core/testing/route-args";
import {
  expectPost,
  locationOf,
  withSummaries,
} from "#/core/testing/route-cases";
import { itExplainsLoadErrors, recordPosts } from "#/core/testing/route-page";

vi.mock(
  "#/core/infra/api-clients.server",
  () => import("#/core/testing/fake-api-clients-server"),
);

const PATH = "/app/workspace/apps/initiatives/new";
const FORM = { name: "Health", startDate: "2026-01", endDate: "2026-Q4" };

describe("the new initiative page", () => {
  it("loads the life plan", async () => {
    withSummaries([], { aspects: [{ ref_id: "1" }] });

    expect(await page.loader(loaderArgs(PATH))).toMatchObject({
      allAspects: [{ ref_id: "1" }],
      lifePlan: null,
      place: null,
    });
    expect(
      await page.loader(loaderArgs(`${PATH}?aspect=1&goal=2`)),
    ).toMatchObject({ place: { aspectRefId: "1", goalRefId: "2" } });
  });

  it("makes the initiative and opens it", async () => {
    await expectPost(page.action, {
      path: PATH,
      form: FORM,
      calls: "initiatives.initiativeCreate",
      with: expect.objectContaining({ name: "Health", end_date: "2026-Q4" }),
      returns: { new_initiative: { ref_id: "3" } },
      to: "/app/workspace/apps/initiatives/3",
    });
  });

  it("goes on to the target of what it was made for", async () => {
    await expectPost(page.action, {
      path: `${PATH}?subject=Habit:std:4`,
      form: FORM,
      calls: "initiatives.initiativeCreate",
      with: expect.objectContaining({ name: "Health" }),
      returns: { new_initiative: { ref_id: "3" } },
      to: "/app/workspace/apps/initiatives/3/measures/new?subject=Habit%3Astd%3A4",
    });
  });

  it("comes back to make another", async () => {
    apiClient.initiatives.initiativeCreate.mockResolvedValue({
      new_initiative: { ref_id: "3" },
    } as never);

    const result = await page.action(
      actionArgs(PATH, { intent: CREATE_AND_ANOTHER_INTENT, ...FORM }),
    );

    expect(locationOf(result)).toMatch(/initiatives\/new\?/u);
  });

  it("shows what the WebAPI refused", async () => {
    apiClient.initiatives.initiativeCreate.mockRejectedValue(
      makeApiError(422, validationErrorBody("name", "Too long")),
    );

    expect(await page.action(actionArgs(PATH, FORM))).toMatchObject({
      theType: "some-error-no-data",
    });
  });

  it("posts what is filled in", async () => {
    const posts = recordPosts();
    const root = anAspect("1", "Life", null);
    const { user } = renderRoute(page, {
      path: PATH,
      loaderData: {
        place: null,
        rootAspect: root,
        lifePlan: aLifePlan(),
        allAspects: [root],
        allChapters: [],
        allGoals: [],
        allMilestones: [],
      },
      action: posts.action,
    });

    await user.type(await screen.findByLabelText("Name"), "Health");
    await user.click(screen.getByRole("button", { name: "Create" }));

    await expect
      .poll(() => posts.last())
      .toMatchObject({
        intent: "create",
        name: "Health",
        startDate: "2026-06",
        endDate: "2026-12",
        aspect: "1",
      });
  });

  itExplainsLoadErrors(page, {
    path: PATH,
    error: "There was an error creating the initiative! Please try again!",
  });
});
