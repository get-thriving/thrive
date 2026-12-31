// @vitest-environment node
import { describe, expect, it, vi } from "vitest";
import {
  makeApiError,
  validationErrorBody,
} from "@jupiter/core/testing/api-error";
import { apiClient } from "@jupiter/core/testing/fake-api-client";
import { actionArgs } from "@jupiter/core/testing/route-args";
import { expectPost } from "@jupiter/core/testing/route-cases";

import { action } from "~/routes/app/workspace/core/locations/upsert-locations";

vi.mock(
  "@jupiter/core/infra/api-clients.server",
  () => import("@jupiter/core/testing/fake-api-clients-server"),
);

const PATH = "/app/workspace/core/locations/upsert-locations";

describe("linking locations to an entity", () => {
  it("links the ones named", async () => {
    expect(
      await expectPost(action, {
        path: PATH,
        form: { owner: "Doc:std:7", locations: " a,b " },
        calls: "locations.locationLinkUpsert",
        with: { owner: "Doc:std:7", locations_ref_ids: ["a", "b"] },
        to: null,
      }),
    ).toEqual({ theType: "no-error-no-data" });
  });

  it("takes them all off with none named", async () => {
    await expectPost(action, {
      path: PATH,
      form: { owner: "Doc:std:7", locations: "  " },
      calls: "locations.locationLinkUpsert",
      with: { owner: "Doc:std:7", locations_ref_ids: [] },
      to: null,
    });
  });

  it("needs an owner", async () => {
    await expect(
      action(actionArgs(PATH, { owner: "", locations: "a" })),
    ).rejects.toMatchObject({ status: 400 });
  });

  it("shows what the WebAPI refused", async () => {
    apiClient.locations.locationLinkUpsert.mockRejectedValue(
      makeApiError(422, validationErrorBody("body", "Not allowed")),
    );

    expect(
      await action(actionArgs(PATH, { owner: "Doc:std:7", locations: "a" })),
    ).toMatchObject({ theType: "some-error-no-data" });
  });
});
