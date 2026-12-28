import { screen } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";
import { AccessLevel } from "@jupiter/webapi-client";

import { makeApiError, validationErrorBody } from "#/core/testing/api-error";
import { apiClient } from "#/core/testing/fake-api-client";
import { actionArgs, loaderArgs } from "#/core/testing/route-args";
import { renderRoute } from "#/core/testing/render";
import { itExplainsLoadErrors, recordPosts } from "#/core/testing/route-page";
import {
  ARCHIVE_AND_REMOVE_INTENTS,
  locationOf,
  noTagsOrContacts,
} from "#/core/testing/route-cases";
import { aTravelWish } from "#/core/apps/vacations/testing/vacation";
import { anAccessStatus } from "#/core/common/sub/access/testing/access-status";
import * as page from "#/core/apps/vacations/routes/vacations/wish-list/$id";

vi.mock(
  "#/core/infra/api-clients.server",
  () => import("#/core/testing/fake-api-clients-server"),
);

const PATH = "/app/workspace/apps/vacations/wish-list/3";
const PARAMS = { id: "3" };

describe("the travel wish page", () => {
  it("loads the wish and where it is to", async () => {
    noTagsOrContacts();
    apiClient.vacations.travelWishLoad.mockResolvedValue({
      travel_wish: { ref_id: "3" },
      tags: [],
      contacts: [],
      locations: [],
      owner: { ref_id: "u" },
    } as never);

    expect(await page.loader(loaderArgs(PATH, PARAMS))).toMatchObject({
      travelWish: { ref_id: "3" },
      contacts: [],
      locations: [],
      accessStatus: null,
    });
  });

  it("is not found for a wish that is not there", async () => {
    noTagsOrContacts();
    apiClient.vacations.travelWishLoad.mockRejectedValue(makeApiError(404));

    await expect(page.loader(loaderArgs(PATH, PARAMS))).rejects.toMatchObject({
      status: 404,
    });
  });

  it("renames the wish, as its row, and stays", async () => {
    apiClient.vacations.travelWishUpdate.mockResolvedValue({} as never);

    const result = await page.action(
      actionArgs(PATH, { intent: "row", row: "name", name: "Japan" }, PARAMS),
    );

    expect(apiClient.vacations.travelWishUpdate).toHaveBeenCalledWith({
      ref_id: "3",
      name: { should_change: true, value: "Japan" },
    });
    expect(result).toEqual({ theType: "no-error-no-data" });
  });

  it("says what the WebAPI refused about the name", async () => {
    apiClient.vacations.travelWishUpdate.mockRejectedValue(
      makeApiError(422, validationErrorBody("name", "Too long")),
    );

    expect(
      await page.action(
        actionArgs(PATH, { intent: "row", row: "name", name: "x" }, PARAMS),
      ),
    ).toMatchObject({ theType: "some-error-no-data" });
  });

  it.each(ARCHIVE_AND_REMOVE_INTENTS)("does %s", async (intent, verb) => {
    const method = `travelWish${verb}` as const;
    apiClient.vacations[method].mockResolvedValue({} as never);

    const result = await page.action(actionArgs(PATH, { intent }, PARAMS));

    expect(apiClient.vacations[method]).toHaveBeenCalledWith({ ref_id: "3" });
    expect(locationOf(result)).toBe("/app/workspace/apps/vacations/wish-list");
  });
});

describe("the travel wish page, shown", () => {
  const PATTERN = "/app/workspace/apps/vacations/wish-list/:id";

  function show(loaded: object = {}) {
    const posts = recordPosts();
    const rendered = renderRoute(page, {
      path: PATH,
      pattern: PATTERN,
      loaderData: {
        travelWish: aTravelWish("3"),
        tags: [],
        contacts: [],
        locations: [],
        owner: { ref_id: "1", name: "Ada" },
        accessStatus: anAccessStatus("TravelWish:std:3"),
        allTags: [],
        allContacts: [],
        ...loaded,
      },
      action: posts.action,
    });
    return { ...rendered, posts };
  }

  it("shows the wish, saves its name and offers to make a vacation of it", async () => {
    const { user, posts } = show();

    expect(await screen.findByRole("textbox", { name: "Name" })).toHaveValue(
      "See Lisbon",
    );
    expect(
      screen
        .getByRole("link", { name: "Create vacation" })
        .getAttribute("href"),
    ).toBe(
      "/app/workspace/apps/vacations/vacation/new-from-wish?travelWishId=3",
    );
    expect(screen.queryByRole("button", { name: "Save" })).toBeNull();
    const name = screen.getByRole("textbox", { name: "Name" });
    await user.clear(name);
    await user.type(name, "See Porto{Enter}");

    await expect
      .poll(() => posts.last())
      .toEqual({ intent: "row", row: "name", name: "See Porto" });
  });

  it("changes nothing for someone who may only read it", async () => {
    show({
      accessStatus: anAccessStatus("TravelWish:std:3", AccessLevel.READER),
    });

    expect(await screen.findByRole("textbox", { name: "Name" })).toBeDisabled();
  });

  itExplainsLoadErrors(page, {
    path: PATH,
    pattern: PATTERN,
    notFound: "Could not find travel wish #3!",
    error: "There was an error loading travel wish #3! Please try again!",
  });
});
