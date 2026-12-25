import { describe, expect, it, vi } from "vitest";
import { makeApiError } from "@jupiter/core/testing/api-error";
import { apiClient } from "@jupiter/core/testing/fake-api-client";
import { loaderArgs } from "@jupiter/core/testing/route-args";
import { aSmartList } from "@jupiter/core/apps/smart_lists/testing/smart-list";
import { aSmartListItem } from "@jupiter/core/apps/smart_lists/testing/smart-list-item";
import { NamedEntityTag } from "@jupiter/webapi-client";
import { screen } from "@testing-library/react";

import * as page from "~/routes/publish/smart-list/$externalId";
import {
  itIsAPublishedPage,
  renderPublishedPage,
} from "~/testing/published-page";

const { loader } = page;

vi.mock(
  "@jupiter/core/infra/api-clients.server",
  () => import("@jupiter/core/testing/fake-api-clients-server"),
);

const work = { ref_id: "t1", name: "work" };
const home = { ref_id: "t2", name: "home" };
const ada = { ref_id: "c1", name: "Ada" };
const bob = { ref_id: "c2", name: "Bob" };

function load() {
  return loader(loaderArgs("/publish/smart-list/ext", { externalId: "ext" }));
}

describe("the published smart list", () => {
  it("loads the items with their tags and contacts, each tag and contact once", async () => {
    apiClient.smartLists.smartListLoadPublic.mockResolvedValue({
      smart_list: { name: "Books", last_modified_time: "2026-06-15T09:00:00Z" },
      smart_list_items: [{ ref_id: "i1" }, { ref_id: "i2" }, { ref_id: "i3" }],
      smart_list_item_generic_tags: { i1: [work, home], i2: [home] },
      smart_list_item_contacts: { i1: [bob], i3: [ada, bob] },
    } as never);

    const result = await load();

    expect(apiClient.smartLists.smartListLoadPublic).toHaveBeenCalledWith({
      external_id: "ext",
      include_item_tags_and_notes: true,
    });
    expect(result).toMatchObject({
      externalId: "ext",
      genericTagsByItemRefId: { i1: [work, home], i2: [home] },
      contactsByItemRefId: { i1: [bob], i3: [ada, bob] },
      allItemTags: [work, home],
      allContacts: [bob, ada],
    });
    expect(result?.pageMeta).toMatchObject({
      name: "Books",
      summary: "3 items",
      ogType: "website",
    });
  });

  it("has no tags or contacts when no item has any", async () => {
    apiClient.smartLists.smartListLoadPublic.mockResolvedValue({
      smart_list: { name: "Books", last_modified_time: "2026-06-15T09:00:00Z" },
      smart_list_items: [],
    } as never);

    expect(await load()).toMatchObject({
      genericTagsByItemRefId: {},
      contactsByItemRefId: {},
      allItemTags: [],
      allContacts: [],
    });
  });

  it("is not found when nothing is shared there", async () => {
    apiClient.smartLists.smartListLoadPublic.mockRejectedValue(
      makeApiError(404),
    );

    await expect(load()).rejects.toMatchObject({ status: 404 });
  });
});

describe("the published smart list, shown", () => {
  const SHOWN = {
    path: "/publish/ext",
    pattern: "/publish/:externalId",
    entityType: NamedEntityTag.SMART_LIST,
    loaderData: {
      externalId: "ext",
      smartList: aSmartList("1"),
      smartListItems: [
        aSmartListItem("i1"),
        aSmartListItem("i2", { name: "Read Ulysses" as never, is_done: true }),
      ],
      allItemTags: [work],
      allContacts: [ada],
      genericTagsByItemRefId: { i1: [work] },
      contactsByItemRefId: { i2: [ada] },
    },
    shows: "Read Middlemarch",
    notFound: "Could not find published smart list ext!",
    error:
      "There was an error loading published smart list ext! Please try again!",
  };

  itIsAPublishedPage(page, SHOWN);

  it("links each item to its own page in the list", async () => {
    renderPublishedPage(page, SHOWN);

    const links = await screen.findAllByRole("link", { name: /Read/u });
    expect(links.map((link) => link.getAttribute("href"))).toEqual([
      "/smart-list/ext/i1",
      "/smart-list/ext/i2",
    ]);
  });

  it("shows only the items that are done, when asked", async () => {
    renderPublishedPage(page, {
      ...SHOWN,
      path: "/publish/ext?published-smart-list[done]=true",
    });

    expect(await screen.findByText("Read Ulysses")).toBeTruthy();
    expect(screen.queryByText("Read Middlemarch")).toBeNull();
  });

  it("says so when no item has the tags picked", async () => {
    renderPublishedPage(page, {
      ...SHOWN,
      path: "/publish/ext?published-smart-list[tags]=t2",
    });

    expect(await screen.findByText("Nothing To Show")).toBeTruthy();
  });
});
