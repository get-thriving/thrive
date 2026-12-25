import { screen } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";
import type { Doc } from "@jupiter/webapi-client";

import { apiClient } from "#/core/testing/fake-api-client";
import { loaderArgs } from "#/core/testing/route-args";
import { renderRoute } from "#/core/testing/render";
import { itExplainsLoadErrors } from "#/core/testing/route-page";
import { expectPost, publishPosts } from "#/core/testing/route-cases";
import { anAccessStatus } from "#/core/common/sub/access/testing/access-status";
import { aTag } from "#/core/common/sub/tags/testing/tag";
import { aNote } from "#/core/common/sub/notes/testing/note";
import * as page from "#/core/apps/docs/routes/docs/$dirId/doc/$docId";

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

    expect(await page.loader(loaderArgs(PATH, PARAMS))).toMatchObject({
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

    await expect(page.loader(loaderArgs(PATH, PARAMS))).rejects.toMatchObject({
      status: 404,
    });
  });

  it.each([
    ["archive", "docArchive"],
    ["remove", "docRemove"],
  ])("does %s and goes back to the folder", async (intent, method) => {
    await expectPost(page.action, {
      path: PATH,
      params: PARAMS,
      form: { intent },
      calls: `docs.${method}`,
      with: { ref_id: "10" },
      to: "/app/workspace/apps/docs/7",
    });
  });

  it.each(publishPosts(PATH, PARAMS))("does %s", async (_, post) => {
    await expectPost(page.action, post);
  });
});

describe("the doc page, shown", () => {
  const PATTERN = "/app/workspace/apps/docs/:dirId/doc/:docId";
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
    return renderRoute(page, {
      path: PATH,
      pattern: PATTERN,
      loaderData: {
        doc: DOC,
        note: aNote(),
        tags: [aTag("t", "Urgent")],
        location: null,
        publishEntity: null,
        owner: { ref_id: "1", name: "Ada" },
        accessStatus: anAccessStatus("Doc:std:10"),
        allTags: [aTag("t", "Urgent")],
        dirId: "7",
        ...loaded,
      },
      routes: [
        { path: "/app/workspace/apps/docs/update-action", action: () => null },
      ],
    });
  }

  it("shows the doc and its tags, and leads to its settings", async () => {
    show();

    expect(await screen.findByRole("textbox", { name: "Name" })).toHaveValue(
      "Plans",
    );
    expect(screen.getByText(/Urgent/u)).toBeTruthy();
    expect(
      screen.getByRole("link", { name: /Settings/u }).getAttribute("href"),
    ).toBe("/app/workspace/apps/docs/7/doc/10/settings");
  });

  it.each([
    ["someone who may only read it", { accessStatus: null }],
    ["an archived doc", { doc: { ...DOC, archived: true } }],
  ])("changes nothing for %s", async (_, loaded) => {
    show(loaded);

    expect(await screen.findByRole("textbox", { name: "Name" })).toBeDisabled();
  });

  itExplainsLoadErrors(page, {
    path: PATH,
    pattern: PATTERN,
    notFound: "Could not find doc #10!",
    error: "There was an error loading doc #10! Please try again!",
  });
});
