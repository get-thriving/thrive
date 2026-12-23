// @vitest-environment node
import { describe, expect, it, vi } from "vitest";
import { makeApiError } from "@jupiter/core/testing/api-error";
import { apiClient } from "@jupiter/core/testing/fake-api-client";
import { loaderArgs } from "@jupiter/core/testing/route-args";

import { loader } from "~/routes/publish/doc/dirtree/$externalId/$dirId/$docId";

vi.mock(
  "@jupiter/core/infra/api-clients.server",
  () => import("@jupiter/core/testing/fake-api-clients-server"),
);

const URL_PATH = "/publish/ext/d/doc";
const PARAMS = { externalId: "ext", dirId: "d", docId: "doc" };

describe("the published page of a doc", () => {
  it("loads what was shared", async () => {
    apiClient.docs.docLoadPublicFromDir.mockResolvedValue({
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

    expect(apiClient.docs.docLoadPublicFromDir).toHaveBeenCalledWith({
      external_id: "ext",
      dir_ref_id: "d",
      ref_id: "doc",
    });
    expect(result).toMatchObject({
      dirId: "d",
      doc: {
        k: "doc",
        name: "Shared",
        last_modified_time: "2026-06-15T09:00:00Z",
      },
      externalId: "ext",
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
    apiClient.docs.docLoadPublicFromDir.mockResolvedValue({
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
    apiClient.docs.docLoadPublicFromDir.mockRejectedValue(makeApiError(404));

    await expect(loader(loaderArgs(URL_PATH, PARAMS))).rejects.toMatchObject({
      status: 404,
    });
  });
});
