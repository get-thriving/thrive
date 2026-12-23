// @vitest-environment node
import { describe, expect, it, vi } from "vitest";

import { apiClient } from "#/core/testing/fake-api-client";
import { loaderArgs } from "#/core/testing/route-args";
import { noTagsOrContacts } from "#/core/testing/route-cases";
import { loader } from "#/core/apps/vacations/routes/vacations/wish-list";

vi.mock(
  "#/core/infra/api-clients.server",
  () => import("#/core/testing/fake-api-clients-server"),
);

describe("the wish list", () => {
  it("loads the wishes with their tags", async () => {
    noTagsOrContacts();
    apiClient.vacations.travelWishFind.mockResolvedValue({
      entries: [{ travel_wish: { ref_id: "1" } }],
    } as never);

    expect(
      await loader(loaderArgs("/app/workspace/apps/vacations/wish-list")),
    ).toEqual({
      entries: [{ travel_wish: { ref_id: "1" } }],
      allTags: [],
      allContacts: [],
    });
    expect(apiClient.vacations.travelWishFind).toHaveBeenCalledWith({
      allow_archived: false,
      include_tags: true,
    });
  });
});
