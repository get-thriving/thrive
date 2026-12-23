// @vitest-environment node
import { describe, expect, it, vi } from "vitest";
import {
  makeApiError,
  validationErrorBody,
} from "@jupiter/core/testing/api-error";
import { apiClient } from "@jupiter/core/testing/fake-api-client";
import { actionArgs } from "@jupiter/core/testing/route-args";
import { expectPost } from "@jupiter/core/testing/route-cases";

import { action } from "~/routes/app/workspace/account/api-key/new";

vi.mock(
  "@jupiter/core/infra/api-clients.server",
  () => import("@jupiter/core/testing/fake-api-clients-server"),
);

const PATH = "/app/workspace/account/api-key/new";

describe("the new API key page under account", () => {
  it("makes the key and gives it back, to be shown once", async () => {
    expect(
      await expectPost(action, {
        path: PATH,
        form: { name: "Laptop" },
        calls: "apiKey.aPiKeyCreate",
        with: { name: "Laptop" },
        returns: { api_key: { ref_id: "k", token: "secret" } },
        to: null,
      }),
    ).toEqual({
      theType: "no-error-some-data",
      data: { created: true, apiKey: { ref_id: "k", token: "secret" } },
    });
  });

  it("shows what the WebAPI refused", async () => {
    apiClient.apiKey.aPiKeyCreate.mockRejectedValue(
      makeApiError(422, validationErrorBody("name", "Too long")),
    );

    expect(await action(actionArgs(PATH, { name: "Laptop" }))).toMatchObject({
      theType: "some-error-no-data",
    });
  });
});
