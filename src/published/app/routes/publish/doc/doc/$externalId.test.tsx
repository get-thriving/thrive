import { describe, expect, it, vi } from "vitest";
import { makeApiError } from "@jupiter/core/testing/api-error";
import { apiClient } from "@jupiter/core/testing/fake-api-client";
import { loaderArgs } from "@jupiter/core/testing/route-args";
import { aDocEntry } from "@jupiter/core/apps/docs/testing/dir";
import { aNote } from "@jupiter/core/common/sub/notes/testing/note";
import { NamedEntityTag } from "@jupiter/webapi-client";

import { itIsAPublishedPage } from "~/testing/published-page";
import * as page from "~/routes/publish/doc/doc/$externalId";

const { loader } = page;

vi.mock(
  "@jupiter/core/infra/api-clients.server",
  () => import("@jupiter/core/testing/fake-api-clients-server"),
);

// Editor.js needs a real browser.
vi.mock("@jupiter/core/infra/component/block-editor.js", () => ({
  default: () => null,
}));

const URL_PATH = "/publish/ext";
const PARAMS = { externalId: "ext" };

describe("the published page of a doc", () => {
  it("loads what was shared", async () => {
    apiClient.docs.docLoadPublic.mockResolvedValue({
      doc: {
        k: "doc",
        name: "Shared",
        last_modified_time: "2026-06-15T09:00:00Z",
      },
      location: { k: "location" },
      note: { k: "note" },
      tags: { k: "tags" },
    } as never);

    const result = await loader(loaderArgs(URL_PATH, PARAMS));

    expect(apiClient.docs.docLoadPublic).toHaveBeenCalledWith({
      external_id: "ext",
    });
    expect(result).toMatchObject({
      doc: {
        k: "doc",
        name: "Shared",
        last_modified_time: "2026-06-15T09:00:00Z",
      },
      location: { k: "location" },
      note: { k: "note" },
      tags: { k: "tags" },
    });
    expect(result?.pageMeta).toMatchObject({
      name: "Shared",
      canonicalUrl: expect.stringContaining(URL_PATH),
    });
  });

  it("fills in what the owner did not share", async () => {
    apiClient.docs.docLoadPublic.mockResolvedValue({
      doc: {
        k: "doc",
        name: "Shared",
        last_modified_time: "2026-06-15T09:00:00Z",
      },
      note: { k: "note" },
    } as never);

    expect(await loader(loaderArgs(URL_PATH, PARAMS))).toMatchObject({
      location: null,
      tags: [],
    });
  });

  it("is not found when nothing is shared there", async () => {
    apiClient.docs.docLoadPublic.mockRejectedValue(makeApiError(404));

    await expect(loader(loaderArgs(URL_PATH, PARAMS))).rejects.toMatchObject({
      status: 404,
    });
  });
});

describe("the published page of a doc, shown", () => {
  itIsAPublishedPage(page, {
    path: "/publish/ext",
    pattern: "/publish/:externalId",
    entityType: NamedEntityTag.DOC,
    loaderData: {
      doc: aDocEntry("10", "Plan", {
        created: "2026-06-01T09:00:00Z",
        modified: "2026-06-02T09:00:00Z",
      }).doc,
      note: aNote(),
      tags: [],
      location: null,
    },
    shows: "Plan",
    notFound: "Could not find published doc ext!",
    error: "There was an error loading published doc ext! Please try again!",
  });
});
