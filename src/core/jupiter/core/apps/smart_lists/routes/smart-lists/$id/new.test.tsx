// @vitest-environment node
import { describe, expect, it, vi } from "vitest";

import { apiClient } from "#/core/testing/fake-api-client";
import { actionArgs, loaderArgs } from "#/core/testing/route-args";
import { expectPost, locationOf } from "#/core/testing/route-cases";
import { CREATE_AND_ANOTHER_INTENT } from "#/core/infra/create-and-another";
import {
  action,
  loader,
} from "#/core/apps/smart_lists/routes/smart-lists/$id/new";

vi.mock(
  "#/core/infra/api-clients.server",
  () => import("#/core/testing/fake-api-clients-server"),
);

const PATH = "/app/workspace/apps/smart-lists/1/new";
const PARAMS = { id: "1" };

describe("the new item page", () => {
  it("loads the list the item goes in", async () => {
    apiClient.smartLists.smartListLoad.mockResolvedValue({
      smart_list: { ref_id: "1" },
    } as never);

    expect(await loader(loaderArgs(PATH, PARAMS))).toEqual({
      smartList: { ref_id: "1" },
    });
  });

  it("adds the item to the list and opens it", async () => {
    await expectPost(action, {
      path: PATH,
      params: PARAMS,
      form: { name: "Dune", isDone: "on", url: "https://dune.example" },
      calls: "smartLists.smartListItemCreate",
      with: {
        smart_list_ref_id: "1",
        name: "Dune",
        is_done: true,
        url: "https://dune.example",
      },
      returns: { new_smart_list_item: { ref_id: "5" } },
      to: "/app/workspace/apps/smart-lists/1/5",
    });
  });

  it("sends no link for an empty one", async () => {
    await expectPost(action, {
      path: PATH,
      params: PARAMS,
      form: { name: "Dune", url: "" },
      calls: "smartLists.smartListItemCreate",
      with: {
        smart_list_ref_id: "1",
        name: "Dune",
        is_done: false,
        url: undefined,
      },
      returns: { new_smart_list_item: { ref_id: "5" } },
      to: "/app/workspace/apps/smart-lists/1/5",
    });
  });

  it("comes back to make another", async () => {
    apiClient.smartLists.smartListItemCreate.mockResolvedValue({
      new_smart_list_item: { ref_id: "5" },
    } as never);

    const result = await action(
      actionArgs(
        PATH,
        { intent: CREATE_AND_ANOTHER_INTENT, name: "Dune" },
        PARAMS,
      ),
    );

    expect(locationOf(result)).toMatch(/smart-lists\/1\/new\?/u);
  });
});
