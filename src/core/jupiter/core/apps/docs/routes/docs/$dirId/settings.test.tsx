// @vitest-environment node
import { describe, expect, it, vi } from "vitest";

import { apiClient } from "#/core/testing/fake-api-client";
import { actionArgs, loaderArgs } from "#/core/testing/route-args";
import { expectPost, locationOf } from "#/core/testing/route-cases";
import { action, loader } from "#/core/apps/docs/routes/docs/$dirId/settings";

vi.mock(
  "#/core/infra/api-clients.server",
  () => import("#/core/testing/fake-api-clients-server"),
);

const PATH = "/app/workspace/apps/docs/7/settings";
const PARAMS = { dirId: "7" };

function aDir(refId: string, parent: string | null, name = `Folder ${refId}`) {
  return { ref_id: refId, parent_dir_ref_id: parent, name };
}

function withFolder(dirLoad: Record<string, unknown>, found: unknown[]) {
  apiClient.docs.dirLoad.mockResolvedValue(dirLoad as never);
  apiClient.docs.dirFind.mockResolvedValue({ entries: found } as never);
  apiClient.tags.tagFind.mockResolvedValue({ tags: [] } as never);
}

describe("the folder settings' loader", () => {
  it("loads the folder, its tags and the folders it can move to", async () => {
    withFolder({ dir: aDir("7", "1"), parent_dir_access_status: {} }, [
      { dir: aDir("1", null), tags: [] },
      { dir: aDir("7", "1"), tags: [{ ref_id: "t" }] },
    ]);

    const data = await loader(loaderArgs(PATH, PARAMS));

    expect(data).toMatchObject({
      dir: aDir("7", "1"),
      tags: [{ ref_id: "t" }],
      parentDirAccessible: true,
      dirId: "7",
    });
    expect(data?.allDirs.map((dir) => dir.ref_id)).toEqual(["1", "7"]);
  });

  it("shows the parent of a shared folder by name, when it can be seen", async () => {
    withFolder(
      {
        dir: aDir("7", "1"),
        parent_dir: aDir("1", "0", "Bob's folder"),
        parent_dir_access_status: {},
      },
      [],
    );

    const data = await loader(loaderArgs(PATH, PARAMS));

    expect(data?.allDirs).toContainEqual({
      ...aDir("1", null, "Bob's folder"),
    });
    expect(data?.tags).toEqual([]);
  });

  it("names a parent it may not see as such", async () => {
    withFolder({ dir: aDir("7", "1"), parent_dir_access_status: null }, []);

    const data = await loader(loaderArgs(PATH, PARAMS));

    expect(data?.parentDirAccessible).toBe(false);
    expect(data?.allDirs).toContainEqual(
      expect.objectContaining({
        ref_id: "1",
        name: "Folder (no access)",
        parent_dir_ref_id: null,
      }),
    );
  });
});

describe("the folder settings' action", () => {
  it("renames the folder and moves it", async () => {
    apiClient.docs.dirLoad.mockResolvedValue({
      dir: aDir("7", "1"),
    } as never);

    await expectPost(action, {
      path: PATH,
      params: PARAMS,
      form: { intent: "update", name: "Recipes", parent_dir_ref_id: "2" },
      calls: "docs.dirUpdate",
      with: {
        ref_id: "7",
        name: { should_change: true, value: "Recipes" },
        parent_dir_ref_id: { should_change: true, value: "2" },
      },
      to: "/app/workspace/apps/docs/7",
    });
  });

  it("leaves it where it is when the parent is the same", async () => {
    apiClient.docs.dirLoad.mockResolvedValue({
      dir: aDir("7", "1"),
    } as never);

    await expectPost(action, {
      path: PATH,
      params: PARAMS,
      form: { intent: "update", name: "Recipes", parent_dir_ref_id: "1" },
      calls: "docs.dirUpdate",
      with: expect.objectContaining({
        parent_dir_ref_id: { should_change: false },
      }),
      to: "/app/workspace/apps/docs/7",
    });
  });

  it("does not change the root folder", async () => {
    apiClient.docs.dirLoad.mockResolvedValue({
      dir: aDir("7", null),
    } as never);

    const result = await action(
      actionArgs(
        PATH,
        { intent: "update", name: "Recipes", parent_dir_ref_id: "1" },
        PARAMS,
      ),
    );

    expect(apiClient.docs.dirUpdate).not.toHaveBeenCalled();
    expect(locationOf(result)).toBe(PATH);
  });
});
