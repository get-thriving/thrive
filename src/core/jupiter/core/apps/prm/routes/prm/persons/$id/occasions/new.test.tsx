import { screen } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";
import { OccasionKind, Schedulability } from "@jupiter/webapi-client";

import { makeApiError, validationErrorBody } from "#/core/testing/api-error";
import { apiClient } from "#/core/testing/fake-api-client";
import { actionArgs } from "#/core/testing/route-args";
import { renderRoute } from "#/core/testing/render";
import { itExplainsLoadErrors, recordPosts } from "#/core/testing/route-page";
import { expectPost, locationOf } from "#/core/testing/route-cases";
import { CREATE_AND_ANOTHER_INTENT } from "#/core/infra/create-and-another";
import * as page from "#/core/apps/prm/routes/prm/persons/$id/occasions/new";

vi.mock(
  "#/core/infra/api-clients.server",
  () => import("#/core/testing/fake-api-clients-server"),
);

const PATH = "/app/workspace/apps/prm/persons/1/occasions/new";
const PARAMS = { id: "1" };
const FORM = {
  name: "Birthday",
  kind: OccasionKind.BIRTHDAY,
  date: "1990-06-15",
  schedulability: Schedulability.NOT_SCHEDULABLE,
};

describe("the new occasion page", () => {
  it("adds the occasion to the person and opens it", async () => {
    await expectPost(page.action, {
      path: PATH,
      params: PARAMS,
      form: FORM,
      calls: "prm.occasionCreate",
      with: {
        person_ref_id: "1",
        name: "Birthday",
        kind: OccasionKind.BIRTHDAY,
        date: "1990-06-15",
        schedulability: Schedulability.NOT_SCHEDULABLE,
      },
      returns: { new_occasion: { ref_id: "o1" } },
      to: "/app/workspace/apps/prm/persons/1/occasions/o1",
    });
  });

  it("comes back to add another", async () => {
    apiClient.prm.occasionCreate.mockResolvedValue({
      new_occasion: { ref_id: "o1" },
    } as never);

    const result = await page.action(
      actionArgs(PATH, { intent: CREATE_AND_ANOTHER_INTENT, ...FORM }, PARAMS),
    );

    expect(locationOf(result)).toMatch(/occasions\/new\?/u);
  });

  it("shows what the WebAPI refused", async () => {
    apiClient.prm.occasionCreate.mockRejectedValue(
      makeApiError(422, validationErrorBody("date", "Not a date")),
    );

    expect(await page.action(actionArgs(PATH, FORM, PARAMS))).toMatchObject({
      theType: "some-error-no-data",
    });
  });
});

describe("the new occasion page, shown", () => {
  it("posts the occasion to make", async () => {
    const posts = recordPosts();
    const { user } = renderRoute(page, {
      path: PATH,
      pattern: "/app/workspace/apps/prm/persons/:id/occasions/new",
      loaderData: {},
      action: posts.action,
    });

    await user.type(await screen.findByLabelText("Name"), "Wedding day");
    await user.click(screen.getByRole("button", { name: "Create" }));

    await expect
      .poll(() => posts.last())
      .toMatchObject({ intent: "create", name: "Wedding day" });
  });

  it("makes it and starts the next one on ↵, from the name, which has the focus", async () => {
    const posts = recordPosts();
    const { user } = renderRoute(page, {
      path: PATH,
      pattern: "/app/workspace/apps/prm/persons/:id/occasions/new",
      loaderData: {},
      action: posts.action,
    });

    const name = await screen.findByLabelText("Name");
    expect(name).toHaveFocus();
    await user.type(name, "Wedding day{Enter}");

    await expect
      .poll(() => posts.last())
      .toMatchObject({ intent: "create-and-another", name: "Wedding day" });
    expect(posts.all).toHaveLength(1);
  });

  it("makes it and opens it on ⌘↵", async () => {
    const posts = recordPosts();
    const { user } = renderRoute(page, {
      path: PATH,
      pattern: "/app/workspace/apps/prm/persons/:id/occasions/new",
      loaderData: {},
      action: posts.action,
    });

    await user.type(await screen.findByLabelText("Name"), "Wedding day");
    await user.keyboard("{Control>}{Enter}{/Control}");

    await expect
      .poll(() => posts.last())
      .toMatchObject({ intent: "create", name: "Wedding day" });
  });

  it("keeps the rest of an occasion under More fields", async () => {
    const { user } = renderRoute(page, {
      path: PATH,
      pattern: "/app/workspace/apps/prm/persons/:id/occasions/new",
      loaderData: {},
      action: recordPosts().action,
    });

    const more = await screen.findByRole("button", { name: "More fields" });
    expect(more).toHaveAttribute("aria-expanded", "false");
    await user.click(more);

    expect(
      screen.getByRole("button", { name: "Fewer fields" }),
    ).toHaveAttribute("aria-expanded", "true");
  });

  it("opens the rest when the WebAPI refused one of them", async () => {
    const { user } = renderRoute(page, {
      path: PATH,
      pattern: "/app/workspace/apps/prm/persons/:id/occasions/new",
      loaderData: {},
      action: recordPosts({
        theType: "some-error-no-data",
        globalError: null,
        fieldErrors: { "/date": "Nope" },
      }).action,
    });

    await user.click(await screen.findByRole("button", { name: "Create" }));

    expect(
      await screen.findByRole("button", { name: "Fewer fields" }),
    ).toBeTruthy();
  });

  itExplainsLoadErrors(page, {
    path: PATH,
    pattern: "/app/workspace/apps/prm/persons/:id/occasions/new",
    error: "There was an error creating the occasion! Please try again!",
  });
});
