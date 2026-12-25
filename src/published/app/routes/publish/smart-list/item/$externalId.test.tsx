import { describe, expect, it, vi } from "vitest";
import { makeApiError } from "@jupiter/core/testing/api-error";
import { apiClient } from "@jupiter/core/testing/fake-api-client";
import { loaderArgs } from "@jupiter/core/testing/route-args";
import { aSmartListItem } from "@jupiter/core/apps/smart_lists/testing/smart-list-item";
import { NamedEntityTag } from "@jupiter/webapi-client";

import { itIsAPublishedPage } from "~/testing/published-page";
import * as page from "~/routes/publish/smart-list/item/$externalId";

const { loader } = page;

vi.mock(
  "@jupiter/core/infra/api-clients.server",
  () => import("@jupiter/core/testing/fake-api-clients-server"),
);

const URL_PATH = "/publish/ext";
const PARAMS = { externalId: "ext" };

describe("the published page of a smart list item", () => {
  it("loads what was shared", async () => {
    apiClient.smartLists.smartListItemLoadPublic.mockResolvedValue({
      contacts: { k: "contacts" },
      generic_tags: { k: "generic_tags" },
      item: {
        k: "item",
        name: "Shared",
        last_modified_time: "2026-06-15T09:00:00Z",
      },
      location: { k: "location" },
      note: { k: "note" },
    } as never);

    const result = await loader(loaderArgs(URL_PATH, PARAMS));

    expect(apiClient.smartLists.smartListItemLoadPublic).toHaveBeenCalledWith({
      external_id: "ext",
    });
    expect(result).toMatchObject({
      contacts: { k: "contacts" },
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
    apiClient.smartLists.smartListItemLoadPublic.mockResolvedValue({
      item: {
        k: "item",
        name: "Shared",
        last_modified_time: "2026-06-15T09:00:00Z",
      },
    } as never);

    expect(await loader(loaderArgs(URL_PATH, PARAMS))).toMatchObject({
      contacts: [],
      genericTags: [],
      location: null,
      note: null,
    });
  });

  it("is not found when nothing is shared there", async () => {
    apiClient.smartLists.smartListItemLoadPublic.mockRejectedValue(
      makeApiError(404),
    );

    await expect(loader(loaderArgs(URL_PATH, PARAMS))).rejects.toMatchObject({
      status: 404,
    });
  });
});

describe("the published page of a smart list item, shown", () => {
  itIsAPublishedPage(page, {
    path: "/publish/ext",
    pattern: "/publish/:externalId",
    entityType: NamedEntityTag.SMART_LIST_ITEM,
    loaderData: {
      item: aSmartListItem("1"),
      genericTags: [],
      contacts: [],
      location: null,
      note: null,
    },
    shows: "Read Middlemarch",
    notFound: "Could not find published smart list item ext!",
    error:
      "There was an error loading published smart list item ext! Please try again!",
  });
});
