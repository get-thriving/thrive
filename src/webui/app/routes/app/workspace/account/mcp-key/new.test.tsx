// @vitest-environment node
import { describe, expect, it, vi } from "vitest";
import {
  makeApiError,
  validationErrorBody,
} from "@jupiter/core/testing/api-error";
import { apiClient } from "@jupiter/core/testing/fake-api-client";
import { actionArgs } from "@jupiter/core/testing/route-args";
import { expectPost } from "@jupiter/core/testing/route-cases";

import { action } from "~/routes/app/workspace/account/mcp-key/new";

vi.mock(
  "@jupiter/core/infra/api-clients.server",
  () => import("@jupiter/core/testing/fake-api-clients-server"),
);

const PATH = "/app/workspace/account/mcp-key/new";

describe("the new MCP key page under account", () => {
  it("makes the key and gives it back, to be shown once", async () => {
    expect(
      await expectPost(action, {
        path: PATH,
        form: { name: "Laptop" },
        calls: "mcpKey.mCpKeyCreate",
        with: { name: "Laptop" },
        returns: { mcp_key: { ref_id: "k", token: "secret" } },
        to: null,
      }),
    ).toEqual({
      theType: "no-error-some-data",
      data: { created: true, mcpKey: { ref_id: "k", token: "secret" } },
    });
  });

  it("shows what the WebAPI refused", async () => {
    apiClient.mcpKey.mCpKeyCreate.mockRejectedValue(
      makeApiError(422, validationErrorBody("name", "Too long")),
    );

    expect(await action(actionArgs(PATH, { name: "Laptop" }))).toMatchObject({
      theType: "some-error-no-data",
    });
  });
});
