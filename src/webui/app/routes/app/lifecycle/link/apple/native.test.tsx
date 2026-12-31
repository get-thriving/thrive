// @vitest-environment node
import { describe, expect, it, vi } from "vitest";
import {
  makeApiError,
  validationErrorBody,
} from "@jupiter/core/testing/api-error";
import { apiClient } from "@jupiter/core/testing/fake-api-client";
import { actionArgs } from "@jupiter/core/testing/route-args";
import { expectPost, locationOf } from "@jupiter/core/testing/route-cases";

import { action } from "~/routes/app/lifecycle/link/apple/native";

vi.mock(
  "@jupiter/core/infra/api-clients.server",
  () => import("@jupiter/core/testing/fake-api-clients-server"),
);

const { globalProperties } = vi.hoisted(() => ({
  globalProperties: {
    env: "production",
    hostedGlobalWebUiUrl: "https://app.example.com",
  },
}));

vi.mock("@jupiter/core/config-server", () => ({
  GLOBAL_PROPERTIES: globalProperties,
}));
vi.mock("~/logic/config.server", () => ({
  SERVICE_PROPERTIES: {
    webUiUrl: "https://preview.example.com",
    sessionCookieSecure: true,
    sessionCookieSecret: "test-secret",
  },
}));

const PATH = "/app/lifecycle/link/apple/native";

describe("linking a Apple account from the app shell", () => {
  it("links it and goes back to the account, reloading what the app knows", async () => {
    await expectPost(action, {
      path: PATH,
      form: { code: "c" },
      calls: "auth.linkAppleNative",
      with: { apple_auth_code: "c", apple_user_json: null },
      to: "/app/workspace/account?invalidateTopLevel=true",
    });
  });

  it("goes back to the account saying why the link failed", async () => {
    apiClient.auth.linkAppleNative.mockRejectedValue(
      makeApiError(422, validationErrorBody(null, "Linked to another account")),
    );

    expect(locationOf(await action(actionArgs(PATH, { code: "c" })))).toBe(
      `/app/workspace/account?linkError=${encodeURIComponent("Linked to another account")}`,
    );
  });

  it("fails on any other error", async () => {
    apiClient.auth.linkAppleNative.mockRejectedValue(makeApiError(500));

    await expect(action(actionArgs(PATH, { code: "c" }))).rejects.toBeDefined();
  });
});
