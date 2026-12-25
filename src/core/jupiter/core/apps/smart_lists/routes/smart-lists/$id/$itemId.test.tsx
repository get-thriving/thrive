// @vitest-environment node
import { describe, expect, it, vi } from "vitest";

import { makeApiError, validationErrorBody } from "#/core/testing/api-error";
import { apiClient } from "#/core/testing/fake-api-client";
import { actionArgs, loaderArgs } from "#/core/testing/route-args";
import {
  expectPost,
  noTagsOrContacts,
  publishPosts,
} from "#/core/testing/route-cases";
import {
  action,
  loader,
} from "#/core/apps/smart_lists/routes/smart-lists/$id/$itemId";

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

    expect(await loader(loaderArgs(PATH, PARAMS))).toMatchObject({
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

  it("saves the item and goes back to the list", async () => {
    await expectPost(action, {
      path: PATH,
      params: PARAMS,
      form: { intent: "update", name: "Dune", url: "" },
      calls: "smartLists.smartListItemUpdate",
      with: {
        ref_id: "5",
        name: { should_change: true, value: "Dune" },
        is_done: { should_change: true, value: false },
        url: { should_change: true, value: undefined },
      },
      to: LIST,
    });
  });

  it("adds a note to the item", async () => {
    await expectPost(action, {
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
    await expectPost(action, {
      path: PATH,
      params: PARAMS,
      form: { intent },
      calls: `smartLists.${method}`,
      with: { ref_id: "5" },
      to: LIST,
    });
  });

  it.each(publishPosts(PATH, PARAMS))("does %s", async (_, post) => {
    await expectPost(action, post);
  });

  it("shows what the WebAPI refused", async () => {
    apiClient.smartLists.smartListItemUpdate.mockRejectedValue(
      makeApiError(422, validationErrorBody("name", "Too long")),
    );

    expect(
      await action(
        actionArgs(PATH, { intent: "update", name: "Dune" }, PARAMS),
      ),
    ).toMatchObject({ theType: "some-error-no-data" });
  });
});
