// @vitest-environment node
import { describe, expect, it, vi } from "vitest";
import {
  makeApiError,
  validationErrorBody,
} from "@jupiter/core/testing/api-error";
import { apiClient } from "@jupiter/core/testing/fake-api-client";
import { actionArgs } from "@jupiter/core/testing/route-args";
import { expectPost } from "@jupiter/core/testing/route-cases";

import * as page from "~/routes/app/workspace/core/locations/upsert-from-candidate";

vi.mock(
  "@jupiter/core/infra/api-clients.server",
  () => import("@jupiter/core/testing/fake-api-clients-server"),
);

const PATH = "/app/workspace/core/locations/upsert-from-candidate";

describe("linking a search result to an entity as a location", () => {
  it("sends the place and gives back the location", async () => {
    expect(
      await expectPost(page.action, {
        path: PATH,
        form: {
          owner: "Doc:std:7",
          name: " Cafe ",
          addressLine: "1 Main St",
          country: "RO",
          latitude: "44.43",
          longitude: "26.1",
        },
        calls: "locations.locationLinkUpsertFromCandidate",
        with: {
          owner: "Doc:std:7",
          name: "Cafe",
          address_line: "1 Main St",
          country: "RO",
          gps: { latitude: 44.43, longitude: 26.1 },
        },
        returns: { new_location: { ref_id: "l" } },
        to: null,
      }),
    ).toEqual({
      theType: "no-error-some-data",
      data: { location: { ref_id: "l" } },
    });
  });

  it("sends no position and nothing for the blank fields", async () => {
    await expectPost(page.action, {
      path: PATH,
      form: {
        owner: "Doc:std:7",
        name: "Cafe",
        addressLine: " ",
        latitude: "",
        longitude: "",
      },
      calls: "locations.locationLinkUpsertFromCandidate",
      with: {
        owner: "Doc:std:7",
        name: "Cafe",
        address_line: null,
        country: null,
        gps: null,
      },
      returns: { new_location: { ref_id: "l" } },
      to: null,
    });
  });

  it("shows what the WebAPI refused", async () => {
    apiClient.locations.locationLinkUpsertFromCandidate.mockRejectedValue(
      makeApiError(422, validationErrorBody("name", "Needed")),
    );

    expect(
      await page.action(actionArgs(PATH, { owner: "Doc:std:7" })),
    ).toMatchObject({
      theType: "some-error-no-data",
    });
  });

  it("asks for the longitude too", async () => {
    const result = await page.action(
      actionArgs(PATH, {
        owner: "Person:std:4",
        name: "Cafe",
        latitude: "44.43",
        longitude: "",
      }),
    );

    expect(result).toMatchObject({
      theType: "some-error-no-data",
      fieldErrors: { "/gps/longitude": expect.any(String) },
    });
  });
});
