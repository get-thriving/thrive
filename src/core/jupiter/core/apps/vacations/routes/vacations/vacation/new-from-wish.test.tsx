// @vitest-environment node
import { describe, expect, it, vi } from "vitest";

import { makeApiError, validationErrorBody } from "#/core/testing/api-error";
import { apiClient } from "#/core/testing/fake-api-client";
import { actionArgs, loaderArgs } from "#/core/testing/route-args";
import { locationOf } from "#/core/testing/route-cases";
import {
  action,
  loader,
} from "#/core/apps/vacations/routes/vacations/vacation/new-from-wish";

vi.mock(
  "#/core/infra/api-clients.server",
  () => import("#/core/testing/fake-api-clients-server"),
);

const PATH = "/app/workspace/apps/vacations/vacation/new-from-wish";

describe("the page that turns a wish into a vacation", () => {
  it("loads the wish named in the address", async () => {
    apiClient.vacations.travelWishLoad.mockResolvedValue({
      travel_wish: { ref_id: "3" },
      tags: [],
    } as never);

    expect(await loader(loaderArgs(`${PATH}?travelWishId=3`))).toEqual({
      travelWish: { ref_id: "3" },
      tags: [],
      contacts: [],
      locations: [],
    });
    expect(apiClient.vacations.travelWishLoad).toHaveBeenCalledWith({
      ref_id: "3",
      allow_archived: false,
    });
  });

  it("makes the vacation from the wish and opens it", async () => {
    apiClient.vacations.vacationCreateFromTravelWish.mockResolvedValue({
      new_vacation: { ref_id: "5" },
    } as never);

    const result = await action(
      actionArgs(PATH, {
        travelWishId: "3",
        startDate: "2026-07-01",
        endDate: "2026-07-08",
      }),
    );

    expect(
      apiClient.vacations.vacationCreateFromTravelWish,
    ).toHaveBeenCalledWith({
      travel_wish_ref_id: "3",
      start_date: "2026-07-01",
      end_date: "2026-07-08",
    });
    expect(locationOf(result)).toBe("/app/workspace/apps/vacations/vacation/5");
  });

  it("shows what the WebAPI refused", async () => {
    apiClient.vacations.vacationCreateFromTravelWish.mockRejectedValue(
      makeApiError(422, validationErrorBody(null, "Already a vacation")),
    );

    expect(
      await action(
        actionArgs(PATH, { travelWishId: "3", startDate: "", endDate: "" }),
      ),
    ).toMatchObject({ theType: "some-error-no-data" });
  });
});
