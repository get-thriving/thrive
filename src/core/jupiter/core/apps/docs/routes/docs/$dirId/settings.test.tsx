import { screen } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";

import { apiClient } from "#/core/testing/fake-api-client";
import { actionArgs, loaderArgs } from "#/core/testing/route-args";
import { renderRoute } from "#/core/testing/render";
import { itExplainsLoadErrors, recordPosts } from "#/core/testing/route-page";
import { makeApiError, validationErrorBody } from "#/core/testing/api-error";
import { aDir } from "#/core/apps/docs/testing/dir";
import { anAccessStatus } from "#/core/common/sub/access/testing/access-status";
import { aTag } from "#/core/common/sub/tags/testing/tag";
import * as page from "#/core/apps/docs/routes/docs/$dirId/settings";

vi.mock(
  "#/core/infra/api-clients.server",
  () => import("#/core/testing/fake-api-clients-server"),
);

const PATH = "/app/workspace/apps/docs/7/settings";
const PARAMS = { dirId: "7" };

function withFolder(dirLoad: Record<string, unknown>, found: unknown[]) {
  apiClient.docs.dirLoad.mockResolvedValue(dirLoad as never);
  apiClient.docs.dirFind.mockResolvedValue({ entries: found } as never);
  apiClient.tags.tagFind.mockResolvedValue({ tags: [] } as never);
}

describe("the folder settings' loader", () => {
  it("loads the folder, its tags and the folders it can move to", async () => {
    withFolder(
      { dir: aDir("7", "Folder 7", "1"), parent_dir_access_status: {} },
      [
        { dir: aDir("1", "Folder 1", null), tags: [] },
        { dir: aDir("7", "Folder 7", "1"), tags: [{ ref_id: "t" }] },
      ],
    );

    const data = await page.loader(loaderArgs(PATH, PARAMS));

    expect(data).toMatchObject({
      dir: aDir("7", "Folder 7", "1"),
      tags: [{ ref_id: "t" }],
      parentDirAccessible: true,
      dirId: "7",
    });
    expect(data?.allDirs.map((dir) => dir.ref_id)).toEqual(["1", "7"]);
  });

  it("shows the parent of a shared folder by name, when it can be seen", async () => {
    withFolder(
      {
        dir: aDir("7", "Folder 7", "1"),
        parent_dir: aDir("1", "Bob's folder", "0"),
        parent_dir_access_status: {},
      },
      [],
    );

    const data = await page.loader(loaderArgs(PATH, PARAMS));

    expect(data?.allDirs).toContainEqual({
      ...aDir("1", "Bob's folder", null),
    });
    expect(data?.tags).toEqual([]);
  });

  it("names a parent it may not see as such", async () => {
    withFolder(
      { dir: aDir("7", "Folder 7", "1"), parent_dir_access_status: null },
      [],
    );

    const data = await page.loader(loaderArgs(PATH, PARAMS));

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
  it.each([
    [
      { row: "name", name: "Recipes" },
      {
        name: { should_change: true, value: "Recipes" },
        parent_dir_ref_id: { should_change: false },
      },
    ],
    [
      { row: "parent", parent_dir_ref_id: "2" },
      {
        name: { should_change: false },
        parent_dir_ref_id: { should_change: true, value: "2" },
      },
    ],
    [
      { row: "parent", parent_dir_ref_id: "1" },
      {
        name: { should_change: false },
        parent_dir_ref_id: { should_change: false },
      },
    ],
  ])("saves the row %o alone, and stays", async (row, changes) => {
    apiClient.docs.dirLoad.mockResolvedValue({
      dir: aDir("7", "Folder 7", "1"),
    } as never);
    apiClient.docs.dirUpdate.mockResolvedValue({} as never);

    const result = await page.action(
      actionArgs(PATH, { intent: "row", ...row }, PARAMS),
    );

    expect(apiClient.docs.dirUpdate).toHaveBeenCalledWith({
      ref_id: "7",
      ...changes,
    });
    expect(result).toEqual({ theType: "no-error-no-data" });
  });

  it("does not change the root folder", async () => {
    apiClient.docs.dirLoad.mockResolvedValue({
      dir: aDir("7", "Folder 7", null),
    } as never);

    const result = await page.action(
      actionArgs(PATH, { intent: "row", row: "name", name: "Recipes" }, PARAMS),
    );

    expect(apiClient.docs.dirUpdate).not.toHaveBeenCalled();
    expect(result).toEqual({ theType: "no-error-no-data" });
  });

  it("says what the WebAPI refused about a row", async () => {
    apiClient.docs.dirLoad.mockResolvedValue({
      dir: aDir("7", "Folder 7", "1"),
    } as never);
    apiClient.docs.dirUpdate.mockRejectedValue(
      makeApiError(422, validationErrorBody("name", "Too long")),
    );

    expect(
      await page.action(
        actionArgs(PATH, { intent: "row", row: "name", name: "x" }, PARAMS),
      ),
    ).toMatchObject({ theType: "some-error-no-data" });
  });
});

describe("the folder settings page, shown", () => {
  const PATTERN = "/app/workspace/apps/docs/:dirId/settings";

  function show(loaded: object = {}) {
    const posts = recordPosts();
    const rendered = renderRoute(page, {
      path: PATH,
      pattern: PATTERN,
      loaderData: {
        dir: aDir("7", "Work", "1"),
        tags: [],
        owner: { ref_id: "1", name: "Ada" },
        accessStatus: anAccessStatus("Dir:std:7"),
        allDirs: [aDir("1", "Root", null), aDir("7", "Work", "1")],
        parentDirAccessible: true,
        allTags: [aTag("t", "Urgent")],
        dirId: "7",
        ...loaded,
      },
      action: posts.action,
    });
    return { ...rendered, posts };
  }

  it("renames the folder as its row, with no Save", async () => {
    const { user, posts } = show();

    const name = await screen.findByRole("textbox", { name: "Name" });
    expect(screen.queryByRole("button", { name: "Save" })).toBeNull();
    await user.clear(name);
    await user.type(name, "Office{Enter}");

    await expect
      .poll(() => posts.last())
      .toEqual({ intent: "row", row: "name", name: "Office" });
  });

  it("keeps the root folder's name and place", async () => {
    show({ dir: aDir("1", "Root", null) });

    expect(
      await screen.findByText(/The collection root folder cannot be renamed/u),
    ).toBeTruthy();
    expect(screen.getByRole("textbox", { name: "Name" })).toBeDisabled();
    expect(screen.queryByRole("button", { name: "Save" })).toBeNull();
  });

  itExplainsLoadErrors(page, {
    path: PATH,
    pattern: PATTERN,
    notFound: "Could not find this folder!",
    error: "There was an error loading folder settings! Please try again!",
  });
});
