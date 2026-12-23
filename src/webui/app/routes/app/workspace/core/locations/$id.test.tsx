// @vitest-environment node
import { describe, expect, it, vi } from "vitest";
import {
  makeApiError,
  validationErrorBody,
} from "@jupiter/core/testing/api-error";
import { apiClient } from "@jupiter/core/testing/fake-api-client";
import { actionArgs, loaderArgs } from "@jupiter/core/testing/route-args";
import { expectPost } from "@jupiter/core/testing/route-cases";

import { action, loader } from "~/routes/app/workspace/core/locations/$id";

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

    expect(await loader(loaderArgs(PATH, PARAMS))).toEqual({
      location: { ref_id: "1" },
    });
    expect(apiClient.locations.locationLoad).toHaveBeenCalledWith({
      ref_id: "1",
      allow_archived: true,
    });
  });

  it("is not found for a location that is not there", async () => {
    apiClient.locations.locationLoad.mockRejectedValue(makeApiError(404));

    await expect(loader(loaderArgs(PATH, PARAMS))).rejects.toMatchObject({
      status: 404,
    });
  });

  it("changes the location and stays on it", async () => {
    await expectPost(action, {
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
    await expectPost(action, {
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
    await expectPost(action, {
      path: PATH,
      params: PARAMS,
      form: { intent: "archive" },
      calls: "locations.locationArchive",
      with: { ref_id: "1" },
      to: "/app/workspace/core/locations",
    });
  });

  it("removes the location and goes back to the list", async () => {
    await expectPost(action, {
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
      await action(actionArgs(PATH, { intent: "update" }, PARAMS)),
    ).toMatchObject({ theType: "some-error-no-data" });
  });
});
