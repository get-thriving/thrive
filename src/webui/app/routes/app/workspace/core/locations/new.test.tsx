// @vitest-environment node
import { describe, expect, it, vi } from "vitest";
import {
  makeApiError,
  validationErrorBody,
} from "@jupiter/core/testing/api-error";
import { apiClient } from "@jupiter/core/testing/fake-api-client";
import { actionArgs } from "@jupiter/core/testing/route-args";
import { expectPost, locationOf } from "@jupiter/core/testing/route-cases";
import { CREATE_AND_ANOTHER_INTENT } from "@jupiter/core/infra/create-and-another";

import { action } from "~/routes/app/workspace/core/locations/new";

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
    await expectPost(action, {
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
    const result = await action(actionArgs(PATH, { ...FORM, longitude: "" }));

    expect(result).toMatchObject({
      theType: "some-error-no-data",
      fieldErrors: { "/gps/longitude": expect.any(String) },
    });
    expect(apiClient.locations.locationCreate).not.toHaveBeenCalled();
  });

  it("opens the location it already had, and says so", async () => {
    await expectPost(action, {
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

    const result = await action(
      actionArgs(PATH, { intent: CREATE_AND_ANOTHER_INTENT, ...FORM }),
    );

    expect(locationOf(result)).toMatch(to);
  });

  it("shows what the WebAPI refused", async () => {
    apiClient.locations.locationCreate.mockRejectedValue(
      makeApiError(422, validationErrorBody("name", "Needed")),
    );

    expect(await action(actionArgs(PATH, FORM))).toMatchObject({
      theType: "some-error-no-data",
    });
  });
});
