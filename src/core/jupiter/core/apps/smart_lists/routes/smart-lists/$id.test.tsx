// @vitest-environment node
import { describe, expect, it, vi } from "vitest";

import { makeApiError } from "#/core/testing/api-error";
import { apiClient } from "#/core/testing/fake-api-client";
import { loaderArgs } from "#/core/testing/route-args";
import {
  expectPost,
  noTagsOrContacts,
  publishPosts,
} from "#/core/testing/route-cases";
import { action, loader } from "#/core/apps/smart_lists/routes/smart-lists/$id";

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

    expect(await loader(loaderArgs(PATH, PARAMS))).toMatchObject({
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

    await expect(loader(loaderArgs(PATH, PARAMS))).rejects.toMatchObject({
      status: 404,
    });
  });

  it.each([
    ["archive", "smartListArchive"],
    ["remove", "smartListRemove"],
  ])("does %s and goes back to the lists", async (intent, method) => {
    await expectPost(action, {
      path: PATH,
      params: PARAMS,
      form: { intent },
      calls: `smartLists.${method}`,
      with: { ref_id: "1" },
      to: "/app/workspace/apps/smart-lists",
    });
  });

  it.each(publishPosts(PATH, PARAMS))("does %s", async (_, post) => {
    await expectPost(action, post);
  });
});
