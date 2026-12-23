// @vitest-environment node
import { describe, expect, it, vi } from "vitest";

import { makeApiError } from "#/core/testing/api-error";
import { apiClient } from "#/core/testing/fake-api-client";
import { actionArgs, loaderArgs } from "#/core/testing/route-args";
import {
  ARCHIVE_AND_REMOVE_INTENTS,
  locationOf,
  noTagsOrContacts,
} from "#/core/testing/route-cases";
import {
  action,
  loader,
} from "#/core/apps/vacations/routes/vacations/wish-list/$id";

vi.mock(
  "#/core/infra/api-clients.server",
  () => import("#/core/testing/fake-api-clients-server"),
);

const PATH = "/app/workspace/apps/vacations/wish-list/3";
const PARAMS = { id: "3" };

describe("the travel wish page", () => {
  it("loads the wish and where it is to", async () => {
    noTagsOrContacts();
    apiClient.vacations.travelWishLoad.mockResolvedValue({
      travel_wish: { ref_id: "3" },
      tags: [],
      owner: { ref_id: "u" },
    } as never);

    expect(await loader(loaderArgs(PATH, PARAMS))).toMatchObject({
      travelWish: { ref_id: "3" },
      contacts: [],
      locations: [],
      accessStatus: null,
    });
  });

  it("is not found for a wish that is not there", async () => {
    noTagsOrContacts();
    apiClient.vacations.travelWishLoad.mockRejectedValue(makeApiError(404));

    await expect(loader(loaderArgs(PATH, PARAMS))).rejects.toMatchObject({
      status: 404,
    });
  });

  it("renames the wish", async () => {
    apiClient.vacations.travelWishUpdate.mockResolvedValue({} as never);

    const result = await action(
      actionArgs(PATH, { intent: "update", name: "Japan" }, PARAMS),
    );

    expect(apiClient.vacations.travelWishUpdate).toHaveBeenCalledWith({
      ref_id: "3",
      name: { should_change: true, value: "Japan" },
    });
    expect(locationOf(result)).toBe("/app/workspace/apps/vacations/wish-list");
  });

  it.each(ARCHIVE_AND_REMOVE_INTENTS)("does %s", async (intent, verb) => {
    const method = `travelWish${verb}` as const;
    apiClient.vacations[method].mockResolvedValue({} as never);

    const result = await action(actionArgs(PATH, { intent }, PARAMS));

    expect(apiClient.vacations[method]).toHaveBeenCalledWith({ ref_id: "3" });
    expect(locationOf(result)).toBe("/app/workspace/apps/vacations/wish-list");
  });
});
