import { screen } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";
import type { Doc } from "@jupiter/webapi-client";

import { apiClient } from "#/core/testing/fake-api-client";
import { actionArgs, loaderArgs } from "#/core/testing/route-args";
import { renderRoute } from "#/core/testing/render";
import { itExplainsLoadErrors, recordPosts } from "#/core/testing/route-page";
import { makeApiError, validationErrorBody } from "#/core/testing/api-error";
import { expectPost } from "#/core/testing/route-cases";
import { aDir } from "#/core/apps/docs/testing/dir";
import { anAccessStatus } from "#/core/common/sub/access/testing/access-status";
import { aTag } from "#/core/common/sub/tags/testing/tag";
import * as page from "#/core/apps/docs/routes/docs/$dirId/doc/$docId/settings";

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

    expect(await page.loader(loaderArgs(PATH, PARAMS))).toMatchObject({
      doc: { ref_id: "10" },
      parentDirAccessible: true,
      allDirs: [{ ref_id: "1" }, { ref_id: "7" }],
      docId: "10",
    });
  });

  it("names a folder it may not see as such", async () => {
    withDoc("7", ["1"]);

    const data = await page.loader(loaderArgs(PATH, PARAMS));

    expect(data?.parentDirAccessible).toBe(false);
    expect(data?.allDirs).toContainEqual(
      expect.objectContaining({ ref_id: "7", name: "Folder (no access)" }),
    );
  });

  it("is not found in a folder it is not in", async () => {
    withDoc("8", ["8"]);

    await expect(page.loader(loaderArgs(PATH, PARAMS))).rejects.toMatchObject({
      status: 404,
    });
  });
});

describe("the doc settings' action", () => {
  it("renames the doc, as its row, and stays", async () => {
    apiClient.docs.docLoad.mockResolvedValue({ doc: aDoc("7") } as never);
    apiClient.docs.docUpdate.mockResolvedValue({} as never);

    const result = await page.action(
      actionArgs(PATH, { intent: "row", row: "name", name: "Plans" }, PARAMS),
    );

    expect(apiClient.docs.docUpdate).toHaveBeenCalledWith({
      ref_id: "10",
      name: { should_change: true, value: "Plans" },
      parent_dir_ref_id: { should_change: false },
    });
    expect(result).toEqual({ theType: "no-error-no-data" });
  });

  it("moves the doc and opens its settings in its new folder", async () => {
    apiClient.docs.docLoad.mockResolvedValue({ doc: aDoc("7") } as never);

    await expectPost(page.action, {
      path: PATH,
      params: PARAMS,
      form: { intent: "row", row: "parent", parent_dir_ref_id: "2" },
      calls: "docs.docUpdate",
      with: {
        ref_id: "10",
        name: { should_change: false },
        parent_dir_ref_id: { should_change: true, value: "2" },
      },
      to: "/app/workspace/apps/docs/2/doc/10/settings",
    });
  });

  it("leaves it where it is when the folder is the same", async () => {
    apiClient.docs.docLoad.mockResolvedValue({ doc: aDoc("7") } as never);
    apiClient.docs.docUpdate.mockResolvedValue({} as never);

    const result = await page.action(
      actionArgs(
        PATH,
        { intent: "row", row: "parent", parent_dir_ref_id: "7" },
        PARAMS,
      ),
    );

    expect(apiClient.docs.docUpdate).toHaveBeenCalledWith(
      expect.objectContaining({ parent_dir_ref_id: { should_change: false } }),
    );
    expect(result).toEqual({ theType: "no-error-no-data" });
  });

  it("does not change an archived doc", async () => {
    apiClient.docs.docLoad.mockResolvedValue({ doc: aDoc("7", true) } as never);

    const result = await page.action(
      actionArgs(PATH, { intent: "row", row: "name", name: "Plans" }, PARAMS),
    );

    expect(apiClient.docs.docUpdate).not.toHaveBeenCalled();
    expect(result).toEqual({ theType: "no-error-no-data" });
  });

  it("is not found in a folder the doc is not in", async () => {
    apiClient.docs.docLoad.mockResolvedValue({ doc: aDoc("8") } as never);

    await expect(
      page.action(
        actionArgs(PATH, { intent: "row", row: "name", name: "Plans" }, PARAMS),
      ),
    ).rejects.toMatchObject({ status: 404 });
  });

  it("says what the WebAPI refused about a row", async () => {
    apiClient.docs.docLoad.mockResolvedValue({ doc: aDoc("7") } as never);
    apiClient.docs.docUpdate.mockRejectedValue(
      makeApiError(422, validationErrorBody("name", "Too long")),
    );

    expect(
      await page.action(
        actionArgs(PATH, { intent: "row", row: "name", name: "x" }, PARAMS),
      ),
    ).toMatchObject({ theType: "some-error-no-data" });
  });
});

describe("the doc settings page, shown", () => {
  const PATTERN = "/app/workspace/apps/docs/:dirId/doc/:docId/settings";
  const DOC = {
    ref_id: "10",
    version: 1,
    archived: false,
    created_time: "2026-06-01T09:00:00Z",
    last_modified_time: "2026-06-01T09:00:00Z",
    name: "Plans",
    doc_collection_ref_id: "1",
    parent_dir_ref_id: "7",
    idempotency_key: "key-10",
  } as unknown as Doc;

  function show(loaded: object = {}) {
    const posts = recordPosts();
    const rendered = renderRoute(page, {
      path: PATH,
      pattern: PATTERN,
      loaderData: {
        doc: DOC,
        tags: [],
        location: null,
        owner: { ref_id: "1", name: "Ada" },
        accessStatus: anAccessStatus("Doc:std:10"),
        allDirs: [aDir("1", "Root", null), aDir("7", "Work", "1")],
        parentDirAccessible: true,
        allTags: [aTag("t", "Urgent")],
        dirId: "7",
        docId: "10",
        ...loaded,
      },
      action: posts.action,
    });
    return { ...rendered, posts };
  }

  it("renames the doc as its row, with no Save", async () => {
    const { user, posts } = show();

    const name = await screen.findByRole("textbox", { name: "Name" });
    expect(screen.queryByRole("button", { name: "Save" })).toBeNull();
    await user.clear(name);
    await user.type(name, "Big plans{Enter}");

    await expect
      .poll(() => posts.last())
      .toEqual({ intent: "row", row: "name", name: "Big plans" });
  });

  it("says an archived doc cannot change", async () => {
    show({ doc: { ...DOC, archived: true } });

    expect(
      await screen.findByText(
        "This doc is archived; settings cannot be edited.",
      ),
    ).toBeTruthy();
    expect(screen.getByRole("textbox", { name: "Name" })).toBeDisabled();
    expect(screen.queryByRole("button", { name: "Save" })).toBeNull();
  });

  itExplainsLoadErrors(page, {
    path: PATH,
    pattern: PATTERN,
    notFound: "Could not find doc #10!",
    error: "There was an error loading doc settings #10! Please try again!",
  });
});
