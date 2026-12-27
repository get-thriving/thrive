import { screen } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";
import type { Location } from "@jupiter/webapi-client";
import {
  makeApiError,
  validationErrorBody,
} from "@jupiter/core/testing/api-error";
import { apiClient } from "@jupiter/core/testing/fake-api-client";
import { actionArgs, loaderArgs } from "@jupiter/core/testing/route-args";
import { renderRoute } from "@jupiter/core/testing/render";
import {
  itExplainsLoadErrors,
  recordPosts,
} from "@jupiter/core/testing/route-page";
import { expectPost } from "@jupiter/core/testing/route-cases";

import * as page from "~/routes/app/workspace/core/locations/$id";

vi.mock(
  "@jupiter/core/infra/api-clients.server",
  () => import("@jupiter/core/testing/fake-api-clients-server"),
);

const PATH = "/app/workspace/core/locations/1";
const PARAMS = { id: "1" };

describe("the location page", () => {
  it("loads the location, archived or not", async () => {
    apiClient.locations.locationLoad.mockResolvedValue({
      location: { ref_id: "1" },
    } as never);

    expect(await page.loader(loaderArgs(PATH, PARAMS))).toEqual({
      location: { ref_id: "1" },
    });
    expect(apiClient.locations.locationLoad).toHaveBeenCalledWith({
      ref_id: "1",
      allow_archived: true,
    });
  });

  it("is not found for a location that is not there", async () => {
    apiClient.locations.locationLoad.mockRejectedValue(makeApiError(404));

    await expect(page.loader(loaderArgs(PATH, PARAMS))).rejects.toMatchObject({
      status: 404,
    });
  });

  const NO_CHANGE = { should_change: false };
  const NOTHING = {
    name: NO_CHANGE,
    is_key: NO_CHANGE,
    address_line: NO_CHANGE,
    country: NO_CHANGE,
    gps: NO_CHANGE,
  };

  it.each([
    [
      { row: "name", name: " Cafe " },
      { name: { should_change: true, value: "Cafe" } },
    ],
    [
      { row: "key", isKey: "true" },
      { is_key: { should_change: true, value: true } },
    ],
    [
      { row: "key", isKey: "false" },
      { is_key: { should_change: true, value: false } },
    ],
    [
      { row: "address", addressLine: "1 Main St" },
      { address_line: { should_change: true, value: "1 Main St" } },
    ],
    [
      { row: "country", country: " " },
      { country: { should_change: true, value: null } },
    ],
    [
      { row: "gps", latitude: "44.43", longitude: "26.1" },
      {
        gps: {
          should_change: true,
          value: { latitude: 44.43, longitude: 26.1 },
        },
      },
    ],
    [
      { row: "gps", latitude: "", longitude: " " },
      { gps: { should_change: true, value: null } },
    ],
  ])("saves the row %o alone, and stays", async (row, changes) => {
    apiClient.locations.locationUpdate.mockResolvedValue({} as never);

    const result = await page.action(
      actionArgs(PATH, { intent: "row", ...row }, PARAMS),
    );

    expect(apiClient.locations.locationUpdate).toHaveBeenCalledWith({
      ref_id: "1",
      ...NOTHING,
      ...changes,
    });
    expect(result).toEqual({ theType: "no-error-no-data" });
  });

  it("asks for the longitude too", async () => {
    expect(
      await page.action(
        actionArgs(
          PATH,
          { intent: "row", row: "gps", latitude: "44.4", longitude: "" },
          PARAMS,
        ),
      ),
    ).toMatchObject({
      fieldErrors: { "/gps/longitude": expect.any(String) },
    });
    expect(apiClient.locations.locationUpdate).not.toHaveBeenCalled();
  });

  it("archives the location and goes back to the list", async () => {
    await expectPost(page.action, {
      path: PATH,
      params: PARAMS,
      form: { intent: "archive" },
      calls: "locations.locationArchive",
      with: { ref_id: "1" },
      to: "/app/workspace/core/locations",
    });
  });

  it("removes the location and goes back to the list", async () => {
    await expectPost(page.action, {
      path: PATH,
      params: PARAMS,
      form: { intent: "remove" },
      calls: "locations.locationRemove",
      with: { ref_id: "1" },
      to: "/app/workspace/core/locations",
    });
  });

  it("says what the WebAPI refused about a row", async () => {
    apiClient.locations.locationUpdate.mockRejectedValue(
      makeApiError(422, validationErrorBody("name", "Needed")),
    );

    expect(
      await page.action(
        actionArgs(PATH, { intent: "row", row: "name", name: "" }, PARAMS),
      ),
    ).toMatchObject({ theType: "some-error-no-data" });
  });
});

describe("the location page, shown", () => {
  function showLocation(path = PATH, location: Partial<Location> = {}) {
    const posts = recordPosts();
    const rendered = renderRoute(page, {
      path,
      pattern: "/app/workspace/core/locations/:id",
      loaderData: {
        location: {
          ref_id: "1",
          name: "Home",
          is_key: false,
          archived: false,
          address_line: "1 Main St",
          country: "RO",
          lat: 44.4,
          lng: 26.1,
          ...location,
        },
      },
      action: posts.action,
    });
    return { posts, ...rendered };
  }

  it("shows the location, and saves its name as a row, with no Save", async () => {
    const { posts, user } = showLocation();

    const name = await screen.findByRole("textbox", { name: "Name" });
    expect(name).toHaveValue("Home");
    expect(screen.getByRole("textbox", { name: "Address" })).toHaveValue(
      "1 Main St",
    );
    expect(screen.getByRole("spinbutton", { name: "Latitude" })).toHaveValue(
      44.4,
    );
    expect(screen.queryByRole("button", { name: "Save" })).toBeNull();
    expect(screen.queryByRole("button", { name: "Update" })).toBeNull();
    await user.clear(name);
    await user.type(name, "House{Enter}");

    await expect
      .poll(() => posts.last())
      .toEqual({ intent: "row", row: "name", name: "House" });
  });

  it("saves the key as its row", async () => {
    const { posts, user } = showLocation();

    await user.click(await screen.findByRole("button", { name: "Key" }));

    await expect
      .poll(() => posts.last())
      .toEqual({ intent: "row", row: "key", isKey: "true" });
  });

  it("saves the latitude and the longitude together", async () => {
    const { posts, user } = showLocation();

    const longitude = await screen.findByRole("spinbutton", {
      name: "Longitude",
    });
    await user.clear(longitude);
    await user.type(longitude, "27{Enter}");

    await expect
      .poll(() => posts.last())
      .toEqual({
        intent: "row",
        row: "gps",
        latitude: "44.4",
        longitude: "27",
      });
  });

  it("holds a latitude without a longitude", async () => {
    const { posts, user } = showLocation();

    const longitude = await screen.findByRole("spinbutton", {
      name: "Longitude",
    });
    await user.clear(longitude);
    await user.type(longitude, "{Enter}");

    expect(await screen.findByText(/Give the longitude too/u)).toBeTruthy();
    expect(posts.all).toHaveLength(0);
  });

  it("leaves blank what is not known, and says when it was found again", async () => {
    showLocation(`${PATH}?deduped=true`, {
      address_line: null,
      country: null,
      lat: null,
      lng: null,
    });

    expect(await screen.findByText(/already existed/u)).toBeTruthy();
    expect(screen.getByRole("textbox", { name: "Address" })).toHaveValue("");
    expect(screen.getByRole("spinbutton", { name: "Latitude" })).toHaveValue(
      null,
    );
  });

  it.each([
    [/Archive…/u, "archive", false],
    [/Delete permanently…/u, "remove", true],
  ])("does %s, once asked to confirm", async (entry, intent, archived) => {
    const { posts, user } = showLocation(PATH, { archived });

    await user.click(await screen.findByRole("button", { name: "Menu" }));
    await user.click(screen.getByRole("menuitem", { name: entry }));
    await user.click(await screen.findByRole("button", { name: /Yes/u }));

    await expect.poll(() => posts.last()).toMatchObject({ intent });
  });

  itExplainsLoadErrors(page, {
    path: PATH,
    pattern: "/app/workspace/core/locations/:id",
    notFound: "Could not find location #1!",
    error: "There was an error loading location #1! Please try again!",
  });
});
