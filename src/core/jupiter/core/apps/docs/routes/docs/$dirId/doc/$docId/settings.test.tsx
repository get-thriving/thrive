// @vitest-environment node
import { describe, expect, it, vi } from "vitest";

import { apiClient } from "#/core/testing/fake-api-client";
import { actionArgs, loaderArgs } from "#/core/testing/route-args";
import { expectPost, locationOf } from "#/core/testing/route-cases";
import {
  action,
  loader,
} from "#/core/apps/docs/routes/docs/$dirId/doc/$docId/settings";

vi.mock(
  "#/core/infra/api-clients.server",
  () => import("#/core/testing/fake-api-clients-server"),
);

const PATH = "/app/workspace/apps/docs/7/doc/10/settings";
const PARAMS = { dirId: "7", docId: "10" };

function aDoc(parent: string, archived = false) {
  return {
    ref_id: "10",
    parent_dir_ref_id: parent,
    archived,
    created_time: "2026-06-01T00:00:00Z",
    last_modified_time: "2026-06-02T00:00:00Z",
  };
}

function withDoc(parent: string, dirs: string[]) {
  apiClient.docs.docLoad.mockResolvedValue({
    doc: aDoc(parent),
    tags: [],
  } as never);
  apiClient.docs.dirFind.mockResolvedValue({
    entries: dirs.map((refId) => ({ dir: { ref_id: refId } })),
  } as never);
  apiClient.tags.tagFind.mockResolvedValue({ tags: [] } as never);
}

describe("the doc settings' loader", () => {
  it("loads the doc and the folders it can move to", async () => {
    withDoc("7", ["1", "7"]);

    expect(await loader(loaderArgs(PATH, PARAMS))).toMatchObject({
      doc: { ref_id: "10" },
      parentDirAccessible: true,
      allDirs: [{ ref_id: "1" }, { ref_id: "7" }],
      docId: "10",
    });
  });

  it("names a folder it may not see as such", async () => {
    withDoc("7", ["1"]);

    const data = await loader(loaderArgs(PATH, PARAMS));

    expect(data?.parentDirAccessible).toBe(false);
    expect(data?.allDirs).toContainEqual(
      expect.objectContaining({ ref_id: "7", name: "Folder (no access)" }),
    );
  });

  it("is not found in a folder it is not in", async () => {
    withDoc("8", ["8"]);

    await expect(loader(loaderArgs(PATH, PARAMS))).rejects.toMatchObject({
      status: 404,
    });
  });
});

describe("the doc settings' action", () => {
  it("renames the doc, moves it, and opens it in its new folder", async () => {
    apiClient.docs.docLoad.mockResolvedValue({ doc: aDoc("7") } as never);

    await expectPost(action, {
      path: PATH,
      params: PARAMS,
      form: { intent: "update", name: "Plans", parent_dir_ref_id: "2" },
      calls: "docs.docUpdate",
      with: {
        ref_id: "10",
        name: { should_change: true, value: "Plans" },
        parent_dir_ref_id: { should_change: true, value: "2" },
      },
      to: "/app/workspace/apps/docs/2/doc/10",
    });
  });

  it("leaves it where it is when the folder is the same", async () => {
    apiClient.docs.docLoad.mockResolvedValue({ doc: aDoc("7") } as never);

    await expectPost(action, {
      path: PATH,
      params: PARAMS,
      form: { intent: "update", name: "Plans", parent_dir_ref_id: "7" },
      calls: "docs.docUpdate",
      with: expect.objectContaining({
        parent_dir_ref_id: { should_change: false },
      }),
      to: "/app/workspace/apps/docs/7/doc/10",
    });
  });

  it("does not change an archived doc", async () => {
    apiClient.docs.docLoad.mockResolvedValue({ doc: aDoc("7", true) } as never);

    const result = await action(
      actionArgs(
        PATH,
        { intent: "update", name: "Plans", parent_dir_ref_id: "2" },
        PARAMS,
      ),
    );

    expect(apiClient.docs.docUpdate).not.toHaveBeenCalled();
    expect(locationOf(result)).toBe(PATH);
  });

  it("is not found in a folder the doc is not in", async () => {
    apiClient.docs.docLoad.mockResolvedValue({ doc: aDoc("8") } as never);

    await expect(
      action(
        actionArgs(
          PATH,
          { intent: "update", name: "Plans", parent_dir_ref_id: "2" },
          PARAMS,
        ),
      ),
    ).rejects.toMatchObject({ status: 404 });
  });
});
