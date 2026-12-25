import { describe, expect, it, vi } from "vitest";
import { makeApiError } from "@jupiter/core/testing/api-error";
import { apiClient } from "@jupiter/core/testing/fake-api-client";
import { loaderArgs } from "@jupiter/core/testing/route-args";
import { aSmartListItem } from "@jupiter/core/apps/smart_lists/testing/smart-list-item";
import { NamedEntityTag } from "@jupiter/webapi-client";

import { itIsAPublishedPage } from "~/testing/published-page";
import * as page from "~/routes/publish/smart-list/$externalId/$itemId";

const { loader } = page;

vi.mock(
  "@jupiter/core/infra/api-clients.server",
  () => import("@jupiter/core/testing/fake-api-clients-server"),
);

const URL_PATH = "/publish/ext/it";
const PARAMS = { externalId: "ext", itemId: "it" };

describe("the published page of a smart list item", () => {
  it("loads what was shared", async () => {
    apiClient.smartLists.smartListItemLoadPublicFromSmartList.mockResolvedValue(
      {
        contacts: { k: "contacts" },
        generic_tags: { k: "generic_tags" },
        item: {
          k: "item",
          name: "Shared",
          last_modified_time: "2026-06-15T09:00:00Z",
        },
        location: { k: "location" },
        note: { k: "note" },
      } as never,
    );

    const result = await loader(loaderArgs(URL_PATH, PARAMS));

    expect(
      apiClient.smartLists.smartListItemLoadPublicFromSmartList,
    ).toHaveBeenCalledWith({ external_id: "ext", ref_id: "it" });
    expect(result).toMatchObject({
      contacts: { k: "contacts" },
      externalId: "ext",
      genericTags: { k: "generic_tags" },
      item: {
        k: "item",
        name: "Shared",
        last_modified_time: "2026-06-15T09:00:00Z",
      },
      location: { k: "location" },
      note: { k: "note" },
    });
    expect(result?.pageMeta).toMatchObject({
      name: "Shared",
      canonicalUrl: expect.stringContaining(URL_PATH),
    });
  });

  it("fills in what the owner did not share", async () => {
    apiClient.smartLists.smartListItemLoadPublicFromSmartList.mockResolvedValue(
      {
        item: {
          k: "item",
          name: "Shared",
          last_modified_time: "2026-06-15T09:00:00Z",
        },
      } as never,
    );

    expect(await loader(loaderArgs(URL_PATH, PARAMS))).toMatchObject({
      contacts: [],
      genericTags: [],
      location: null,
      note: null,
    });
  });

  it("is not found when nothing is shared there", async () => {
    apiClient.smartLists.smartListItemLoadPublicFromSmartList.mockRejectedValue(
      makeApiError(404),
    );

    await expect(loader(loaderArgs(URL_PATH, PARAMS))).rejects.toMatchObject({
      status: 404,
    });
  });
});

describe("the published page of a smart list item, shown", () => {
  itIsAPublishedPage(page, {
    path: "/publish/ext/it",
    pattern: "/publish/:externalId/:itemId",
    entityType: NamedEntityTag.SMART_LIST_ITEM,
    loaderData: {
      externalId: "ext",
      item: aSmartListItem("it"),
      genericTags: [],
      contacts: [],
      location: null,
      note: null,
    },
    shows: "Read Middlemarch",
    notFound: "Could not find smart list item it in published smart list ext!",
    error: "There was an error loading smart list item it! Please try again!",
  });
});
