import { screen } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";

import { makeApiError, validationErrorBody } from "#/core/testing/api-error";
import { apiClient } from "#/core/testing/fake-api-client";
import { actionArgs } from "#/core/testing/route-args";
import { renderRoute } from "#/core/testing/render";
import { itExplainsLoadErrors } from "#/core/testing/route-page";
import { locationOf } from "#/core/testing/route-cases";
import * as page from "#/core/apps/vacations/routes/vacations/wish-list/new";
import { CREATE_AND_ANOTHER_INTENT } from "#/core/infra/create-and-another";

vi.mock(
  "#/core/infra/api-clients.server",
  () => import("#/core/testing/fake-api-clients-server"),
);

const PATH = "/app/workspace/apps/vacations/wish-list/new";

describe("the new travel wish page", () => {
  it("makes a wish for the first location picked and opens it", async () => {
    apiClient.vacations.travelWishCreate.mockResolvedValue({
      new_travel_wish: { ref_id: "3" },
    } as never);

    const result = await page.action(
      actionArgs(PATH, { locations: " 12,13 " }),
    );

    expect(apiClient.vacations.travelWishCreate).toHaveBeenCalledWith({
      location_ref_id: "12",
    });
    expect(locationOf(result)).toBe(
      "/app/workspace/apps/vacations/wish-list/3",
    );
  });

  it("comes back to make another", async () => {
    apiClient.vacations.travelWishCreate.mockResolvedValue({
      new_travel_wish: { ref_id: "3" },
    } as never);

    const result = await page.action(
      actionArgs(PATH, { intent: CREATE_AND_ANOTHER_INTENT, locations: "12" }),
    );

    expect(locationOf(result)).toMatch(/wish-list\/new\?/u);
  });

  it("shows what the WebAPI refused", async () => {
    apiClient.vacations.travelWishCreate.mockRejectedValue(
      makeApiError(422, validationErrorBody("location_ref_id", "Pick one")),
    );

    expect(
      await page.action(actionArgs(PATH, { locations: "" })),
    ).toMatchObject({
      theType: "some-error-no-data",
    });
  });
});

describe("the new travel wish page, shown", () => {
  it("waits for a place before it makes the wish", async () => {
    renderRoute(page, { path: PATH, loaderData: {} });

    expect(
      await screen.findByRole("button", { name: "Create" }),
    ).toBeDisabled();
    expect(
      screen.getByRole("button", { name: "Create & Another" }),
    ).toBeDisabled();
  });

  itExplainsLoadErrors(page, {
    path: PATH,
    error: "There was an error creating the travel wish! Please try again!",
  });
});
