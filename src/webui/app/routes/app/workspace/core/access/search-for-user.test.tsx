// @vitest-environment node
import { describe, expect, it, vi } from "vitest";
import {
  makeApiError,
  validationErrorBody,
} from "@jupiter/core/testing/api-error";
import { apiClient } from "@jupiter/core/testing/fake-api-client";
import { loaderArgs } from "@jupiter/core/testing/route-args";

import SearchForUserRoute, {
  loader,
} from "~/routes/app/workspace/core/access/search-for-user";

vi.mock(
  "@jupiter/core/infra/api-clients.server",
  () => import("@jupiter/core/testing/fake-api-clients-server"),
);

const PATH = "/app/workspace/core/access/search-for-user";

describe("searching for someone to share with", () => {
  it("finds the people named like the query, twenty at most", async () => {
    apiClient.application.searchForUser.mockResolvedValue({
      users: [{ ref_id: "bob" }],
    } as never);

    expect(await loader(loaderArgs(`${PATH}?query=%20bo%20`))).toEqual({
      theType: "no-error-some-data",
      data: { users: [{ ref_id: "bob" }] },
    });
    expect(apiClient.application.searchForUser).toHaveBeenCalledWith({
      query: "bo",
      limit: 20,
    });
  });

  it.each([
    ["5", 5],
    ["many", 20],
    ["", 20],
  ])("asks for as many as the limit %j says", async (limit, asked) => {
    apiClient.application.searchForUser.mockResolvedValue({
      users: [],
    } as never);

    await loader(loaderArgs(`${PATH}?query=bob&limit=${limit}`));

    expect(apiClient.application.searchForUser).toHaveBeenCalledWith({
      query: "bob",
      limit: asked,
    });
  });

  it.each(["", "?query=b", "?query=%20%20"])(
    "finds no one for a query as short as %j",
    async (search) => {
      expect(await loader(loaderArgs(`${PATH}${search}`))).toEqual({
        theType: "no-error-some-data",
        data: { users: [] },
      });
      expect(apiClient.application.searchForUser).not.toHaveBeenCalled();
    },
  );

  it("shows what the WebAPI refused", async () => {
    apiClient.application.searchForUser.mockRejectedValue(
      makeApiError(422, validationErrorBody(null, "Not allowed")),
    );

    expect(await loader(loaderArgs(`${PATH}?query=bob`))).toMatchObject({
      theType: "some-error-no-data",
      globalError: "Not allowed",
    });
  });

  it("shows nothing itself", () => {
    expect(SearchForUserRoute()).toBeNull();
  });
});
