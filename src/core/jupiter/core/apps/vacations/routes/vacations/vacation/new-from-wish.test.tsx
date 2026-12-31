import { screen } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";

import { makeApiError, validationErrorBody } from "#/core/testing/api-error";
import { apiClient } from "#/core/testing/fake-api-client";
import { actionArgs, loaderArgs } from "#/core/testing/route-args";
import { renderRoute } from "#/core/testing/render";
import { itExplainsLoadErrors, recordPosts } from "#/core/testing/route-page";
import { locationOf } from "#/core/testing/route-cases";
import { aTravelWish } from "#/core/apps/vacations/testing/vacation";
import { aTag } from "#/core/common/sub/tags/testing/tag";
import * as page from "#/core/apps/vacations/routes/vacations/vacation/new-from-wish";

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
      contacts: [],
      locations: [],
    } as never);

    expect(await page.loader(loaderArgs(`${PATH}?travelWishId=3`))).toEqual({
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

    const result = await page.action(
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
      await page.action(
        actionArgs(PATH, { travelWishId: "3", startDate: "", endDate: "" }),
      ),
    ).toMatchObject({ theType: "some-error-no-data" });
  });
});

describe("the page that turns a wish into a vacation, shown", () => {
  it("shows the wish and posts the vacation to make of it", async () => {
    const posts = recordPosts();
    const { user } = renderRoute(page, {
      path: `${PATH}?travelWishId=3`,
      pattern: PATH,
      loaderData: {
        travelWish: aTravelWish("3"),
        tags: [aTag("t", "Family")],
        contacts: [{ ref_id: "c", name: "Grace" }],
        locations: [{ ref_id: "l", name: "Lisbon" }],
      },
      action: posts.action,
    });

    expect(await screen.findByLabelText("Name")).toHaveValue("See Lisbon");
    expect(screen.getByText(/Family/u)).toBeTruthy();
    expect(screen.getByText(/Grace/u)).toBeTruthy();
    expect(screen.getByText(/Lisbon/u)).toBeTruthy();
    await user.type(screen.getByLabelText("Start Date"), "2026-09-01");
    await user.type(screen.getByLabelText("End Date"), "2026-09-08");
    await user.click(screen.getByRole("button", { name: "Create" }));

    await expect
      .poll(() => posts.last())
      .toMatchObject({
        travelWishId: "3",
        startDate: "2026-09-01",
        endDate: "2026-09-08",
      });
  });

  itExplainsLoadErrors(page, {
    path: `${PATH}?travelWishId=3`,
    pattern: PATH,
    error:
      "There was an error creating the vacation from the travel wish! Please try again!",
  });
});
