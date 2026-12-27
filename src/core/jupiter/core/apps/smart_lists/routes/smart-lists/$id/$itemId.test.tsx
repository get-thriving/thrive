import { screen } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";

import { makeApiError, validationErrorBody } from "#/core/testing/api-error";
import { apiClient } from "#/core/testing/fake-api-client";
import { actionArgs, loaderArgs } from "#/core/testing/route-args";
import { renderRoute } from "#/core/testing/render";
import { itExplainsLoadErrors, recordPosts } from "#/core/testing/route-page";
import {
  expectPost,
  noTagsOrContacts,
  publishPosts,
} from "#/core/testing/route-cases";
import { aSmartListItem } from "#/core/apps/smart_lists/testing/smart-list-item";
import * as page from "#/core/apps/smart_lists/routes/smart-lists/$id/$itemId";

vi.mock(
  "#/core/infra/api-clients.server",
  () => import("#/core/testing/fake-api-clients-server"),
);

const PATH = "/app/workspace/apps/smart-lists/1/5";
const PARAMS = { id: "1", itemId: "5" };
const LIST = "/app/workspace/apps/smart-lists/1";

describe("the smart list item page", () => {
  it("loads the item, its note and its tags", async () => {
    noTagsOrContacts();
    apiClient.smartLists.smartListItemLoad.mockResolvedValue({
      item: { ref_id: "5" },
      contacts: [],
      generic_tags: [],
      note: { ref_id: "6" },
    } as never);

    expect(await page.loader(loaderArgs(PATH, PARAMS))).toMatchObject({
      item: { ref_id: "5" },
      note: { ref_id: "6" },
      contacts: [],
      location: null,
      publishEntity: null,
    });
    expect(apiClient.smartLists.smartListItemLoad).toHaveBeenCalledWith({
      ref_id: "5",
      allow_archived: true,
    });
  });

  it.each([
    [
      { row: "name", name: "Dune" },
      {
        name: { should_change: true, value: "Dune" },
        is_done: { should_change: false },
        url: { should_change: false },
      },
    ],
    [
      { row: "is-done", isDone: "true" },
      {
        name: { should_change: false },
        is_done: { should_change: true, value: true },
        url: { should_change: false },
      },
    ],
    [
      { row: "url", url: "" },
      {
        name: { should_change: false },
        is_done: { should_change: false },
        url: { should_change: true, value: undefined },
      },
    ],
  ])("saves the row %o alone, and stays", async (row, changes) => {
    apiClient.smartLists.smartListItemUpdate.mockResolvedValue({} as never);

    const result = await page.action(
      actionArgs(PATH, { intent: "row", ...row }, PARAMS),
    );

    expect(apiClient.smartLists.smartListItemUpdate).toHaveBeenCalledWith({
      ref_id: "5",
      ...changes,
    });
    expect(result).toEqual({ theType: "no-error-no-data" });
  });

  it("adds a note to the item", async () => {
    await expectPost(page.action, {
      path: PATH,
      params: PARAMS,
      form: { intent: "create-note" },
      calls: "notes.noteCreate",
      with: { owner: "SmartListItem:std:5", content: [] },
      to: PATH,
    });
  });

  it.each([
    ["archive", "smartListItemArchive"],
    ["remove", "smartListItemRemove"],
  ])("does %s and goes back to the list", async (intent, method) => {
    await expectPost(page.action, {
      path: PATH,
      params: PARAMS,
      form: { intent },
      calls: `smartLists.${method}`,
      with: { ref_id: "5" },
      to: LIST,
    });
  });

  it.each(publishPosts(PATH, PARAMS))("does %s", async (_, post) => {
    await expectPost(page.action, post);
  });

  it("shows what the WebAPI refused", async () => {
    apiClient.smartLists.smartListItemUpdate.mockRejectedValue(
      makeApiError(422, validationErrorBody("name", "Too long")),
    );

    expect(
      await page.action(
        actionArgs(PATH, { intent: "row", row: "name", name: "Dune" }, PARAMS),
      ),
    ).toMatchObject({ theType: "some-error-no-data" });
  });
});

describe("the smart list item page, shown", () => {
  const PATTERN = "/app/workspace/apps/smart-lists/:id/:itemId";

  function show(archived = false) {
    const posts = recordPosts();
    const rendered = renderRoute(page, {
      path: PATH,
      pattern: PATTERN,
      loaderData: {
        item: aSmartListItem("5", { archived }),
        genericTags: [],
        contacts: [],
        location: null,
        allTags: [],
        allContacts: [],
        note: null,
        publishEntity: null,
      },
      action: posts.action,
    });
    return { ...rendered, posts };
  }

  it("adds a note when there is none", async () => {
    const { user, posts } = show();

    await user.click(
      await screen.findByRole("button", { name: "Create Note" }),
    );

    await expect
      .poll(() => posts.last())
      .toMatchObject({ intent: "create-note" });
  });

  it("saves its name as a row, with no Save", async () => {
    const { user, posts } = show();

    const name = await screen.findByRole("textbox", { name: "Name" });
    expect(screen.queryByRole("button", { name: "Save" })).toBeNull();
    await user.clear(name);
    await user.type(name, "Dune{Enter}");

    await expect
      .poll(() => posts.last())
      .toEqual({ intent: "row", row: "name", name: "Dune" });
  });

  it("changes nothing of an archived item", async () => {
    show(true);

    expect(await screen.findByRole("textbox", { name: "Name" })).toBeDisabled();
  });

  itExplainsLoadErrors(page, {
    path: PATH,
    pattern: PATTERN,
    notFound: "Could not find item 5 in smart list 1!",
    error:
      "There was an error loading item 5 in smart list 1! Please try again!",
  });
});
