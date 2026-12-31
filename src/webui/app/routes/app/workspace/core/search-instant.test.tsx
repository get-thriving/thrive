// @vitest-environment node
import { describe, expect, it, vi } from "vitest";
import {
  makeApiError,
  validationErrorBody,
} from "@jupiter/core/testing/api-error";
import { apiClient } from "@jupiter/core/testing/fake-api-client";
import { loaderArgs } from "@jupiter/core/testing/route-args";
import { NamedEntityTag } from "@jupiter/webapi-client";

import SearchInstantRoute, {
  loader,
} from "~/routes/app/workspace/core/search-instant";

vi.mock(
  "@jupiter/core/infra/api-clients.server",
  () => import("@jupiter/core/testing/fake-api-clients-server"),
);

const PATH = "/app/workspace/core/search-instant";

describe("searching the workspace as one types", () => {
  it("searches with the filters the query string carries", async () => {
    apiClient.search.search.mockResolvedValue({
      matches: [{ ref_id: "1" }],
    } as never);
    const query = new URLSearchParams({
      query: "plants",
      limit: "5",
      offset: "10",
      includeArchived: "on",
      filterEntityTags: `${NamedEntityTag.DOC},${NamedEntityTag.CHORE}`,
      filterTagRefIds: " t1, ,t2 ",
      filterContactRefIds: "c1",
      filterLocationRefIds: "l1, l2",
      filterCreatedTimeAfter: "2026-01-01",
      filterArchivedTimeBefore: "",
    });

    const result = await loader(loaderArgs(`${PATH}?${query}`));

    expect(apiClient.search.search).toHaveBeenCalledWith({
      query: "plants",
      limit: 5,
      offset: 10,
      include_archived: true,
      filter_entity_tags: [NamedEntityTag.DOC, NamedEntityTag.CHORE],
      filter_tag_ref_ids: ["t1", "t2"],
      filter_contact_ref_ids: ["c1"],
      filter_location_ref_ids: ["l1", "l2"],
      filter_created_time_after: "2026-01-01",
      filter_created_time_before: undefined,
      filter_last_modified_time_after: undefined,
      filter_last_modified_time_before: undefined,
      filter_archived_time_after: undefined,
      filter_archived_time_before: undefined,
    });
    expect(result).toMatchObject({
      theType: "no-error-some-data",
      data: {
        query: "plants",
        includeArchived: true,
        filterTagRefIds: " t1, ,t2 ",
        result: { matches: [{ ref_id: "1" }] },
      },
    });
  });

  it("asks for thirty from the start by default", async () => {
    apiClient.search.search.mockResolvedValue({ matches: [] } as never);

    await loader(loaderArgs(`${PATH}?query=plants&offset=far`));

    const args = apiClient.search.search.mock.calls[0][0];
    expect(args).toMatchObject({ limit: 30, include_archived: false });
    expect(args).not.toHaveProperty("offset");
  });

  it.each(["", "?query=%20%20"])("searches nothing for %j", async (search) => {
    expect(await loader(loaderArgs(`${PATH}${search}`))).toMatchObject({
      theType: "no-error-some-data",
      data: { result: undefined },
    });
    expect(apiClient.search.search).not.toHaveBeenCalled();
  });

  it("shows what the WebAPI refused", async () => {
    apiClient.search.search.mockRejectedValue(
      makeApiError(422, validationErrorBody("query", "Too long")),
    );

    expect(await loader(loaderArgs(`${PATH}?query=plants`))).toMatchObject({
      theType: "some-error-no-data",
    });
  });

  it("shows nothing itself", () => {
    expect(SearchInstantRoute()).toBeNull();
  });
});
