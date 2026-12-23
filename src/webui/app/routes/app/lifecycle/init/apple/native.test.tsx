// @vitest-environment node
import { describe, expect, it, vi } from "vitest";
import {
  makeApiError,
  validationErrorBody,
} from "@jupiter/core/testing/api-error";
import { apiClient } from "@jupiter/core/testing/fake-api-client";
import { actionArgs } from "@jupiter/core/testing/route-args";
import { expectPost, locationOf } from "@jupiter/core/testing/route-cases";
import { AUTH_TOKEN_NAME } from "@jupiter/core/infra/names";

import { getSession } from "~/sessions";
import { action } from "~/routes/app/lifecycle/init/apple/native";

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

const TOKEN = { auth_token_str: "t" };

async function tokenSet(response: unknown) {
  const session = await getSession(
    (response as Response).headers.get("Set-Cookie"),
  );
  return session.get(AUTH_TOKEN_NAME);
}

const PATH = "/app/lifecycle/init/apple/native";

describe("signing in with Apple from the app shell", () => {
  it("signs in and goes to verify the email", async () => {
    const result = await expectPost(action, {
      path: PATH,
      form: { code: "c" },
      calls: "application.initCreateUserOrLoginAppleNative",
      with: { apple_auth_code: "c", apple_user_json: null },
      returns: { auth_token_ext: TOKEN },
      to: "/app/lifecycle/email-verification/verify",
    });

    expect(await tokenSet(result)).toEqual(TOKEN);
  });

  it("says the account is unavailable for an email whose account was closed", async () => {
    apiClient.application.initCreateUserOrLoginAppleNative.mockRejectedValue(
      makeApiError(409),
    );

    expect(locationOf(await action(actionArgs(PATH, { code: "c" })))).toBe(
      "/app/lifecycle/util/user-already-exists",
    );
  });

  it("goes back to the login saying why the sign in failed", async () => {
    apiClient.application.initCreateUserOrLoginAppleNative.mockRejectedValue(
      makeApiError(422, validationErrorBody(null, "No such account")),
    );

    expect(locationOf(await action(actionArgs(PATH, { code: "c" })))).toBe(
      `/app/lifecycle/login/local/login?authError=${encodeURIComponent("No such account")}`,
    );
  });

  it("fails on any other error", async () => {
    apiClient.application.initCreateUserOrLoginAppleNative.mockRejectedValue(
      makeApiError(500),
    );

    await expect(action(actionArgs(PATH, { code: "c" }))).rejects.toBeDefined();
  });
});
