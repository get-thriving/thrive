// @vitest-environment node
import { describe, expect, it, vi } from "vitest";

import { apiClient } from "#/core/testing/fake-api-client";
import { loaderArgs } from "#/core/testing/route-args";
import { expectPost } from "#/core/testing/route-cases";
import {
  action,
  loader,
} from "#/core/apps/smart_lists/routes/smart-lists/$id/details";

vi.mock(
  "#/core/infra/api-clients.server",
  () => import("#/core/testing/fake-api-clients-server"),
);

const PATH = "/app/workspace/apps/smart-lists/1/details";
const PARAMS = { id: "1" };
const LIST = "/app/workspace/apps/smart-lists/1";

describe("the smart list details", () => {
  it("loads the list, its note and its tags", async () => {
    apiClient.smartLists.smartListLoad.mockResolvedValue({
      smart_list: { ref_id: "1" },
      note: null,
      tags: [],
    } as never);
    apiClient.tags.tagFind.mockResolvedValue({ tags: [] } as never);

    expect(await loader(loaderArgs(PATH, PARAMS))).toMatchObject({
      smartList: { ref_id: "1" },
      tags: [],
      allTags: [],
      accessStatus: null,
    });
  });

  it("saves the name and icon", async () => {
    await expectPost(action, {
      path: PATH,
      params: PARAMS,
      form: { intent: "update", name: "Books", icon: "📚" },
      calls: "smartLists.smartListUpdate",
      with: {
        ref_id: "1",
        name: { should_change: true, value: "Books" },
        icon: { should_change: true, value: "📚" },
      },
      to: LIST,
    });
  });

  it("adds a note to the list", async () => {
    await expectPost(action, {
      path: PATH,
      params: PARAMS,
      form: { intent: "create-note" },
      calls: "notes.noteCreate",
      with: { owner: "SmartList:std:1", content: [] },
      to: PATH,
    });
  });

  it("archives the list and stays on it", async () => {
    await expectPost(action, {
      path: PATH,
      params: PARAMS,
      form: { intent: "archive" },
      calls: "smartLists.smartListArchive",
      with: { ref_id: "1" },
      to: LIST,
    });
  });

  it("removes the list and goes back to the lists", async () => {
    await expectPost(action, {
      path: PATH,
      params: PARAMS,
      form: { intent: "remove" },
      calls: "smartLists.smartListRemove",
      with: { ref_id: "1" },
      to: "/app/workspace/apps/smart-lists",
    });
  });
});
