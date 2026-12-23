// @vitest-environment node
import { describe, expect, it, vi } from "vitest";
import {
  makeApiError,
  validationErrorBody,
} from "@jupiter/core/testing/api-error";
import { apiClient } from "@jupiter/core/testing/fake-api-client";
import { actionArgs, loaderArgs } from "@jupiter/core/testing/route-args";
import { expectPost } from "@jupiter/core/testing/route-cases";

import { action, loader } from "~/routes/app/workspace/account/api-key/$id";

vi.mock(
  "@jupiter/core/infra/api-clients.server",
  () => import("@jupiter/core/testing/fake-api-clients-server"),
);

const PATH = "/app/workspace/account/api-key/k";
const PARAMS = { id: "k" };

describe("the API key page under account", () => {
  it("loads the key, archived or not", async () => {
    apiClient.apiKey.aPiKeyLoad.mockResolvedValue({
      api_key: { ref_id: "k" },
    } as never);

    expect(await loader(loaderArgs(PATH, PARAMS))).toEqual({
      apiKey: { ref_id: "k" },
    });
    expect(apiClient.apiKey.aPiKeyLoad).toHaveBeenCalledWith({
      ref_id: "k",
      allow_archived: true,
    });
  });

  it("is not found for a key that is not there", async () => {
    apiClient.apiKey.aPiKeyLoad.mockRejectedValue(makeApiError(404));

    await expect(loader(loaderArgs(PATH, PARAMS))).rejects.toMatchObject({
      status: 404,
    });
  });

  it("renames the key and stays on it", async () => {
    await expectPost(action, {
      path: PATH,
      params: PARAMS,
      form: { intent: "update", name: "Laptop" },
      calls: "apiKey.aPiKeyUpdate",
      with: { ref_id: "k", name: { should_change: true, value: "Laptop" } },
      to: PATH,
    });
  });

  it("archives the key and goes back to the account page", async () => {
    await expectPost(action, {
      path: PATH,
      params: PARAMS,
      form: { intent: "archive" },
      calls: "apiKey.aPiKeyArchive",
      with: { ref_id: "k" },
      to: "/app/workspace/account",
    });
  });

  it("shows what the WebAPI refused", async () => {
    apiClient.apiKey.aPiKeyUpdate.mockRejectedValue(
      makeApiError(422, validationErrorBody("name", "Too long")),
    );

    expect(
      await action(
        actionArgs(PATH, { intent: "update", name: "Laptop" }, PARAMS),
      ),
    ).toMatchObject({ theType: "some-error-no-data" });
  });
});
