// @vitest-environment node
import { describe, expect, it, vi } from "vitest";

import { apiClient } from "#/core/testing/fake-api-client";
import { loaderArgs } from "#/core/testing/route-args";
import { noTagsOrContacts } from "#/core/testing/route-cases";
import { loader } from "#/core/apps/vacations/routes/vacations/vacation";

vi.mock(
  "#/core/infra/api-clients.server",
  () => import("#/core/testing/fake-api-clients-server"),
);

describe("the vacations page", () => {
  it("loads the vacations with their tags", async () => {
    noTagsOrContacts();
    apiClient.vacations.vacationFind.mockResolvedValue({
      entries: [{ vacation: { ref_id: "1" } }],
    } as never);

    expect(
      await loader(loaderArgs("/app/workspace/apps/vacations/vacation")),
    ).toEqual({
      entries: [{ vacation: { ref_id: "1" } }],
      allTags: [],
      allContacts: [],
    });
    expect(apiClient.vacations.vacationFind).toHaveBeenCalledWith(
      expect.objectContaining({ allow_archived: false, include_tags: true }),
    );
  });
});
