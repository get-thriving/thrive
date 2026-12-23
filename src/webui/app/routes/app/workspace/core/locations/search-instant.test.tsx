// @vitest-environment node
import { describe, expect, it, vi } from "vitest";
import {
  makeApiError,
  validationErrorBody,
} from "@jupiter/core/testing/api-error";
import { apiClient } from "@jupiter/core/testing/fake-api-client";
import { loaderArgs } from "@jupiter/core/testing/route-args";

import LocationSearchInstantRoute, {
  loader,
} from "~/routes/app/workspace/core/locations/search-instant";

vi.mock(
  "@jupiter/core/infra/api-clients.server",
  () => import("@jupiter/core/testing/fake-api-clients-server"),
);

const PATH = "/app/workspace/core/locations/search-instant";

describe("searching for a location as one types", () => {
  it("finds the known ones and the places that match, ten at most", async () => {
    apiClient.locations.locationSearch.mockResolvedValue({
      matches: [{ ref_id: "l" }],
    } as never);

    expect(await loader(loaderArgs(`${PATH}?query=%20cafe%20`))).toEqual({
      theType: "no-error-some-data",
      data: { query: " cafe ", result: { matches: [{ ref_id: "l" }] } },
    });
    expect(apiClient.locations.locationSearch).toHaveBeenCalledWith({
      query: "cafe",
      limit: 10,
      include_archived: false,
      include_candidates: true,
    });
  });

  it("leaves the places out and asks for as many as the query says", async () => {
    apiClient.locations.locationSearch.mockResolvedValue({
      matches: [],
    } as never);

    await loader(
      loaderArgs(`${PATH}?query=cafe&limit=3&includeCandidates=false`),
    );

    expect(apiClient.locations.locationSearch).toHaveBeenCalledWith(
      expect.objectContaining({ limit: 3, include_candidates: false }),
    );
  });

  it.each(["", "?query=%20"])("finds nothing for %j", async (search) => {
    expect(await loader(loaderArgs(`${PATH}${search}`))).toMatchObject({
      theType: "no-error-some-data",
      data: { result: undefined },
    });
    expect(apiClient.locations.locationSearch).not.toHaveBeenCalled();
  });

  it("shows what the WebAPI refused", async () => {
    apiClient.locations.locationSearch.mockRejectedValue(
      makeApiError(422, validationErrorBody("query", "Too long")),
    );

    expect(await loader(loaderArgs(`${PATH}?query=cafe`))).toMatchObject({
      theType: "some-error-no-data",
    });
  });

  it("shows nothing itself", () => {
    expect(LocationSearchInstantRoute()).toBeNull();
  });
});
