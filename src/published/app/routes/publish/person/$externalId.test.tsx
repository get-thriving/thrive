// @vitest-environment node
import { describe, expect, it, vi } from "vitest";
import { makeApiError } from "@jupiter/core/testing/api-error";
import { apiClient } from "@jupiter/core/testing/fake-api-client";
import { loaderArgs } from "@jupiter/core/testing/route-args";

import { loader } from "~/routes/publish/person/$externalId";

vi.mock(
  "@jupiter/core/infra/api-clients.server",
  () => import("@jupiter/core/testing/fake-api-clients-server"),
);

const URL_PATH = "/publish/ext";
const PARAMS = { externalId: "ext" };

describe("the published page of a person", () => {
  it("loads what was shared", async () => {
    apiClient.prm.personLoadPublic.mockResolvedValue({
      circle_ref_ids: { k: "circle_ref_ids" },
      circles: { k: "circles" },
      contact: { k: "contact" },
      location: { k: "location" },
      note: { k: "note" },
      occasion_tags_by_ref_id: { k: "occasion_tags_by_ref_id" },
      occasions: { k: "occasions" },
      person: {
        k: "person",
        name: "Shared",
        last_modified_time: "2026-06-15T09:00:00Z",
      },
      tags: { k: "tags" },
    } as never);

    const result = await loader(loaderArgs(URL_PATH, PARAMS));

    expect(apiClient.prm.personLoadPublic).toHaveBeenCalledWith({
      external_id: "ext",
    });
    expect(result).toMatchObject({
      circleRefIds: { k: "circle_ref_ids" },
      circles: { k: "circles" },
      contact: { k: "contact" },
      location: { k: "location" },
      note: { k: "note" },
      occasionTagsByRefId: { k: "occasion_tags_by_ref_id" },
      occasions: { k: "occasions" },
      person: {
        k: "person",
        name: "Shared",
        last_modified_time: "2026-06-15T09:00:00Z",
      },
      tags: { k: "tags" },
    });
    expect(result?.pageMeta).toMatchObject({
      name: "Shared",
      canonicalUrl: expect.stringContaining(URL_PATH),
    });
  });

  it("fills in what the owner did not share", async () => {
    apiClient.prm.personLoadPublic.mockResolvedValue({
      contact: { k: "contact" },
      person: {
        k: "person",
        name: "Shared",
        last_modified_time: "2026-06-15T09:00:00Z",
      },
    } as never);

    expect(await loader(loaderArgs(URL_PATH, PARAMS))).toMatchObject({
      circleRefIds: [],
      circles: [],
      location: null,
      note: null,
      occasionTagsByRefId: {},
      occasions: [],
      tags: [],
    });
  });

  it("is not found when nothing is shared there", async () => {
    apiClient.prm.personLoadPublic.mockRejectedValue(makeApiError(404));

    await expect(loader(loaderArgs(URL_PATH, PARAMS))).rejects.toMatchObject({
      status: 404,
    });
  });
});
