import { screen, act } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";
import { locationRoutes } from "@jupiter/core/common/sub/locations/testing/location-routes";
import {
  makeApiError,
  validationErrorBody,
} from "@jupiter/core/testing/api-error";
import { apiClient } from "@jupiter/core/testing/fake-api-client";
import { actionArgs } from "@jupiter/core/testing/route-args";
import { renderRoute } from "@jupiter/core/testing/render";
import {
  itExplainsLoadErrors,
  recordPosts,
} from "@jupiter/core/testing/route-page";
import { expectPost, locationOf } from "@jupiter/core/testing/route-cases";
import { CREATE_AND_ANOTHER_INTENT } from "@jupiter/core/infra/create-and-another";

import * as page from "~/routes/app/workspace/core/locations/new";

vi.mock(
  "@jupiter/core/infra/api-clients.server",
  () => import("@jupiter/core/testing/fake-api-clients-server"),
);

const PATH = "/app/workspace/core/locations/new";
const FORM = {
  name: " Cafe ",
  isKey: "on",
  addressLine: "1 Main St",
  country: " ",
  latitude: "44.43",
  longitude: "26.1",
};

describe("the new location page", () => {
  it("makes the location and opens it", async () => {
    await expectPost(page.action, {
      path: PATH,
      form: FORM,
      calls: "locations.locationCreate",
      with: {
        name: "Cafe",
        is_key: true,
        address_line: "1 Main St",
        country: null,
        gps: { latitude: 44.43, longitude: 26.1 },
      },
      returns: { new_location: { ref_id: "1" }, deduped: false },
      to: "/app/workspace/core/locations/1",
    });
  });

  it("asks for the longitude too, and sends no NaN", async () => {
    const result = await page.action(
      actionArgs(PATH, { ...FORM, longitude: "" }),
    );

    expect(result).toMatchObject({
      theType: "some-error-no-data",
      fieldErrors: { "/gps/longitude": expect.any(String) },
    });
    expect(apiClient.locations.locationCreate).not.toHaveBeenCalled();
  });

  it("opens the location it already had, and says so", async () => {
    await expectPost(page.action, {
      path: PATH,
      form: { name: "Cafe" },
      calls: "locations.locationCreate",
      with: expect.objectContaining({ is_key: false, gps: null }),
      returns: { new_location: { ref_id: "1" }, deduped: true },
      to: "/app/workspace/core/locations/1?deduped=true",
    });
  });

  it.each([
    [false, /^\/app\/workspace\/core\/locations\/new\?(?!.*deduped)/u],
    [true, /^\/app\/workspace\/core\/locations\/new\?.*deduped=true/u],
  ])("comes back to make another, deduped %s", async (deduped, to) => {
    apiClient.locations.locationCreate.mockResolvedValue({
      new_location: { ref_id: "1" },
      deduped,
    } as never);

    const result = await page.action(
      actionArgs(PATH, { intent: CREATE_AND_ANOTHER_INTENT, ...FORM }),
    );

    expect(locationOf(result)).toMatch(to);
  });

  it("shows what the WebAPI refused", async () => {
    apiClient.locations.locationCreate.mockRejectedValue(
      makeApiError(422, validationErrorBody("name", "Needed")),
    );

    expect(await page.action(actionArgs(PATH, FORM))).toMatchObject({
      theType: "some-error-no-data",
    });
  });
});

describe("the new location page, shown", () => {
  function showNew(path = PATH) {
    const posts = recordPosts();
    const server = locationRoutes();
    const rendered = renderRoute(page, {
      path,
      pattern: PATH,
      action: posts.action,
      routes: server.routes,
    });
    return { posts, ...rendered };
  }

  it("makes the location typed in", async () => {
    const { posts, user } = showNew();

    await user.type(
      await screen.findByRole("combobox", { name: "Name" }),
      "Cafe",
    );
    await user.type(screen.getByLabelText("Address"), "2 Main St");
    await user.type(screen.getByLabelText("Country"), "RO");
    await user.type(screen.getByLabelText("Latitude"), "44.4");
    await user.type(screen.getByLabelText("Longitude"), "26.1");
    await user.click(screen.getByRole("button", { name: "Create" }));

    await expect
      .poll(() => posts.last())
      .toMatchObject({
        intent: "create",
        name: "Cafe",
        addressLine: "2 Main St",
        country: "RO",
        latitude: "44.4",
        longitude: "26.1",
      });
  });

  it("fills in a place picked off the map", async () => {
    const { user } = showNew();

    const name = await screen.findByRole("combobox", { name: "Name" });
    await user.click(name);
    await user.type(name, "park");
    await user.click(
      await screen.findByRole("option", { name: /Central Park/u }),
    );

    expect(screen.getByLabelText("Address")).toHaveValue("5th Ave");
  });

  it("starts from what the address gives, and goes back to it on a reset", async () => {
    const { user } = showNew(
      `${PATH}?name=Cafe&addressLine=1%20Main%20St&country=RO&latitude=44.4&longitude=26.1&deduped=true`,
    );

    const address = await screen.findByLabelText("Address");
    expect(address).toHaveValue("1 Main St");
    expect(screen.getByText(/already existed/u)).toBeTruthy();
    for (const label of ["Address", "Country", "Latitude", "Longitude"]) {
      await user.clear(screen.getByLabelText(label));
    }
    act(() => (address as HTMLInputElement).form!.reset());

    expect(address).toHaveValue("1 Main St");
    expect(screen.getByLabelText("Country")).toHaveValue("RO");
    expect(screen.getByLabelText("Latitude")).toHaveValue(44.4);
    expect(screen.getByLabelText("Longitude")).toHaveValue(26.1);
  });

  itExplainsLoadErrors(page, {
    path: PATH,
    error: "There was an error creating the location! Please try again!",
  });
});
