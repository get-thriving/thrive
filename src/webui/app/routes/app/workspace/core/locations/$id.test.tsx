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

  it("changes the location and stays on it", async () => {
    await expectPost(page.action, {
      path: PATH,
      params: PARAMS,
      form: {
        intent: "update",
        name: " Cafe ",
        isKey: "on",
        addressLine: "1 Main St",
        country: " ",
        latitude: "44.43",
        longitude: "26.1",
      },
      calls: "locations.locationUpdate",
      with: {
        ref_id: "1",
        name: { should_change: true, value: "Cafe" },
        is_key: { should_change: true, value: true },
        address_line: { should_change: true, value: "1 Main St" },
        country: { should_change: true, value: null },
        gps: {
          should_change: true,
          value: { latitude: 44.43, longitude: 26.1 },
        },
      },
      to: PATH,
    });
  });

  it("takes the position off when both fields are blank", async () => {
    await expectPost(page.action, {
      path: PATH,
      params: PARAMS,
      form: { intent: "update", name: "Cafe", latitude: "", longitude: " " },
      calls: "locations.locationUpdate",
      with: expect.objectContaining({
        is_key: { should_change: true, value: false },
        gps: { should_change: true, value: null },
      }),
      to: PATH,
    });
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

  it("shows what the WebAPI refused", async () => {
    apiClient.locations.locationUpdate.mockRejectedValue(
      makeApiError(422, validationErrorBody("name", "Needed")),
    );

    expect(
      await page.action(actionArgs(PATH, { intent: "update" }, PARAMS)),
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

  it("shows the location, and saves what is changed", async () => {
    const { posts, user } = showLocation();

    const name = await screen.findByDisplayValue("Home");
    expect(screen.getByDisplayValue("1 Main St")).toBeTruthy();
    expect(screen.getByDisplayValue("44.4")).toBeTruthy();
    await user.clear(name);
    await user.type(name, "House");
    await user.click(screen.getByRole("button", { name: "Update" }));

    await expect
      .poll(() => posts.last())
      .toMatchObject({
        intent: "update",
        name: "House",
        addressLine: "1 Main St",
        country: "RO",
        latitude: "44.4",
        longitude: "26.1",
      });
  });

  it("leaves blank what is not known, and says when it was found again", async () => {
    showLocation(`${PATH}?deduped=true`, {
      address_line: null,
      country: null,
      lat: null,
      lng: null,
    });

    expect(await screen.findByText(/already existed/u)).toBeTruthy();
    expect(screen.getByLabelText("Address")).toHaveValue("");
    expect(screen.getByLabelText("Latitude")).toHaveValue(null);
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

  it("asks for the longitude too", async () => {
    expect(
      await page.action(
        actionArgs(
          PATH,
          { intent: "update", name: "Home", latitude: "44.4", longitude: "" },
          PARAMS,
        ),
      ),
    ).toMatchObject({
      fieldErrors: { "/gps/longitude": expect.any(String) },
    });
  });

  itExplainsLoadErrors(page, {
    path: PATH,
    pattern: "/app/workspace/core/locations/:id",
    notFound: "Could not find location #1!",
    error: "There was an error loading location #1! Please try again!",
  });
});
