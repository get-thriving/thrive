// @vitest-environment node
import { describe, expect, it, vi } from "vitest";

import { apiClient } from "#/core/testing/fake-api-client";
import { loaderArgs } from "#/core/testing/route-args";
import { expectPost, publishPosts } from "#/core/testing/route-cases";
import { action, loader } from "#/core/apps/docs/routes/docs/$dirId/doc/$docId";

vi.mock(
  "#/core/infra/api-clients.server",
  () => import("#/core/testing/fake-api-clients-server"),
);

const PATH = "/app/workspace/apps/docs/7/doc/10";
const PARAMS = { dirId: "7", docId: "10" };

describe("the doc page", () => {
  it("loads the doc and its note", async () => {
    apiClient.docs.docLoad.mockResolvedValue({
      doc: { ref_id: "10", parent_dir_ref_id: "7" },
      note: { ref_id: "11" },
      tags: [],
    } as never);
    apiClient.tags.tagFind.mockResolvedValue({ tags: [] } as never);

    expect(await loader(loaderArgs(PATH, PARAMS))).toMatchObject({
      doc: { ref_id: "10" },
      note: { ref_id: "11" },
      location: null,
      publishEntity: null,
      dirId: "7",
    });
  });

  it("is not found in a folder it is not in", async () => {
    apiClient.docs.docLoad.mockResolvedValue({
      doc: { ref_id: "10", parent_dir_ref_id: "8" },
    } as never);

    await expect(loader(loaderArgs(PATH, PARAMS))).rejects.toMatchObject({
      status: 404,
    });
  });

  it.each([
    ["archive", "docArchive"],
    ["remove", "docRemove"],
  ])("does %s and goes back to the folder", async (intent, method) => {
    await expectPost(action, {
      path: PATH,
      params: PARAMS,
      form: { intent },
      calls: `docs.${method}`,
      with: { ref_id: "10" },
      to: "/app/workspace/apps/docs/7",
    });
  });

  it.each(publishPosts(PATH, PARAMS))("does %s", async (_, post) => {
    await expectPost(action, post);
  });
});
