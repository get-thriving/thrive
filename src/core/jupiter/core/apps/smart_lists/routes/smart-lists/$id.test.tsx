import { screen } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";

import { makeApiError } from "#/core/testing/api-error";
import { apiClient } from "#/core/testing/fake-api-client";
import { loaderArgs } from "#/core/testing/route-args";
import { renderRoute } from "#/core/testing/render";
import { itExplainsLoadErrors } from "#/core/testing/route-page";
import {
  expectPost,
  noTagsOrContacts,
  publishPosts,
} from "#/core/testing/route-cases";
import { aSmartList } from "#/core/apps/smart_lists/testing/smart-list";
import { aSmartListItem } from "#/core/apps/smart_lists/testing/smart-list-item";
import { anAccessStatus } from "#/core/common/sub/access/testing/access-status";
import { aTag } from "#/core/common/sub/tags/testing/tag";
import * as page from "#/core/apps/smart_lists/routes/smart-lists/$id";

vi.mock(
  "#/core/infra/api-clients.server",
  () => import("#/core/testing/fake-api-clients-server"),
);

const PATH = "/app/workspace/apps/smart-lists/1";
const PARAMS = { id: "1" };

describe("the smart list page", () => {
  it("loads the list, its items and their tags and contacts", async () => {
    noTagsOrContacts();
    apiClient.smartLists.smartListLoad.mockResolvedValue({
      smart_list: { ref_id: "1" },
      smart_list_items: [{ ref_id: "5" }],
      smart_list_item_generic_tags: { "5": [{ ref_id: "t" }] },
    } as never);

    expect(await page.loader(loaderArgs(PATH, PARAMS))).toMatchObject({
      smartList: { ref_id: "1" },
      smartListItems: [{ ref_id: "5" }],
      genericTagsByItemRefId: { "5": [{ ref_id: "t" }] },
      contactsByItemRefId: {},
      publishEntity: null,
      accessStatus: null,
    });
  });

  it("is not found for a list that is not there", async () => {
    noTagsOrContacts();
    apiClient.smartLists.smartListLoad.mockRejectedValue(makeApiError(404));

    await expect(page.loader(loaderArgs(PATH, PARAMS))).rejects.toMatchObject({
      status: 404,
    });
  });

  it.each([
    ["archive", "smartListArchive"],
    ["remove", "smartListRemove"],
  ])("does %s and goes back to the lists", async (intent, method) => {
    await expectPost(page.action, {
      path: PATH,
      params: PARAMS,
      form: { intent },
      calls: `smartLists.${method}`,
      with: { ref_id: "1" },
      to: "/app/workspace/apps/smart-lists",
    });
  });

  it.each(publishPosts(PATH, PARAMS))("does %s", async (_, post) => {
    await expectPost(page.action, post);
  });
});

describe("the smart list page, shown", () => {
  const PATTERN = "/app/workspace/apps/smart-lists/:id";

  function show(
    path = PATH,
    items = [
      aSmartListItem("i1", { is_done: true }),
      aSmartListItem("i2", { name: "Read Persuasion" as never }),
    ],
  ) {
    return renderRoute(page, {
      path,
      pattern: PATTERN,
      loaderData: {
        smartList: aSmartList("1"),
        smartListItems: items,
        allItemTags: [aTag("t1", "Novel")],
        allContacts: [],
        genericTagsByItemRefId: { i1: [aTag("t1", "Novel")] },
        contactsByItemRefId: {},
        publishEntity: null,
        owner: { ref_id: "1", name: "Ada" },
        accessStatus: anAccessStatus("SmartList:1"),
      },
    });
  }

  it("lists the items with their tags", async () => {
    show();

    const read = await screen.findByRole("link", { name: /Middlemarch/u });
    expect(read.getAttribute("href")?.split("?")[0]).toBe(
      "/app/workspace/apps/smart-lists/1/i1",
    );
    expect(read).toHaveTextContent("Novel");
    expect(screen.getByRole("link", { name: /Persuasion/u })).toBeTruthy();
  });

  it("keeps the items not done, when picked", async () => {
    show(`${PATH}?smart-list[done]=false`);

    expect(
      await screen.findByRole("link", { name: /Persuasion/u }),
    ).toBeTruthy();
    expect(screen.queryByRole("link", { name: /Middlemarch/u })).toBeNull();
  });

  it("says to add one when no item is shown", async () => {
    show(PATH, []);

    expect(
      await screen.findByText(
        "There are no items to show with the current filters. You can create a new item.",
      ),
    ).toBeTruthy();
  });

  itExplainsLoadErrors(page, {
    path: PATH,
    pattern: PATTERN,
    notFound: "Could not find smart list #1!",
    error: "There was an error loading smart list #1! Please try again!",
  });
});
