// @vitest-environment node
import { describe, expect, it, vi } from "vitest";
import {
  makeApiError,
  validationErrorBody,
} from "@jupiter/core/testing/api-error";
import { apiClient } from "@jupiter/core/testing/fake-api-client";
import { loaderArgs } from "@jupiter/core/testing/route-args";
import { locationOf } from "@jupiter/core/testing/route-cases";
import { AUTH_TOKEN_NAME } from "@jupiter/core/infra/names";
import { saveAppleOauthState } from "@jupiter/core/auth/sub/apple/oauth-state.server";

import { getSession } from "~/sessions";
import { loader } from "~/routes/app/lifecycle/init/apple/create-or-login-user";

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
const AUTHORIZE = "/app/oauth/authorize?client_id=c&state=s";

async function tokenSet(response: unknown) {
  const session = await getSession(
    (response as Response).headers.get("Set-Cookie"),
  );
  return session.get(AUTH_TOKEN_NAME);
}

const PATH = "/app/lifecycle/init/apple/create-or-login-user";

async function comeBack(query: string, state: string | null = "st") {
  const args = loaderArgs(`${PATH}?${query}`);
  if (state !== null) {
    args.request.headers.set(
      "Cookie",
      (await saveAppleOauthState(state, true)).split(";")[0],
    );
  }
  return loader(args);
}

function stateCleared(response: unknown) {
  return (response as Response).headers
    .getSetCookie()
    .some(
      (cookie) =>
        cookie.includes("Max-Age=0") ||
        cookie.includes("Expires=Thu, 01 Jan 1970"),
    );
}

describe("coming back from Apple", () => {
  it.each([
    ["no state was kept", "state=st&code=c", null],
    ["the state differs", "state=other&code=c", "st"],
  ])("refuses it when %s", async (_why, query, state) => {
    await expect(comeBack(query, state)).rejects.toMatchObject({ status: 401 });
    expect(
      apiClient.application.initCreateUserOrLoginApple,
    ).not.toHaveBeenCalled();
  });

  it("goes back to the login when Apple refused", async () => {
    const response = await comeBack("state=st&error=access_denied");

    expect(locationOf(response)).toBe("/app/lifecycle/login/local/login");
    expect(stateCleared(response)).toBe(true);
  });

  it("goes back to the login, on the way to the app's authorization, when Apple refused", async () => {
    const returnTo = encodeURIComponent(AUTHORIZE);

    expect(
      locationOf(
        await comeBack(`state=st&error=access_denied&returnTo=${returnTo}`),
      ),
    ).toBe(`/app/lifecycle/login/local/login?returnTo=${returnTo}`);
  });

  it("refuses it without a code", async () => {
    await expect(comeBack("state=st")).rejects.toMatchObject({ status: 400 });
  });

  it("signs in and goes to verify the email", async () => {
    apiClient.application.initCreateUserOrLoginApple.mockResolvedValue({
      auth_token_ext: TOKEN,
      new_user: { verified: false },
    } as never);

    const response = await comeBack("state=st&code=c");

    expect(locationOf(response)).toBe(
      "/app/lifecycle/email-verification/verify",
    );
    expect(await tokenSet(response)).toEqual(TOKEN);
    expect(stateCleared(response)).toBe(true);
    expect(
      apiClient.application.initCreateUserOrLoginApple,
    ).toHaveBeenCalledWith({
      apple_auth_code: "c",
      callback_uri: "https://app.example.com/app/lifecycle/init/apple/ready",
      apple_user_json: null,
    });
  });

  it.each([
    [true, AUTHORIZE],
    [false, "/app/lifecycle/email-verification/verify"],
  ])(
    "goes back to the app's authorization only for one verified: %s",
    async (verified, to) => {
      apiClient.application.initCreateUserOrLoginApple.mockResolvedValue({
        auth_token_ext: TOKEN,
        new_user: { verified },
      } as never);

      expect(
        locationOf(
          await comeBack(
            `state=st&code=c&returnTo=${encodeURIComponent(AUTHORIZE)}`,
          ),
        ),
      ).toBe(to);
    },
  );

  it("says the account is unavailable for an email whose account was closed", async () => {
    apiClient.application.initCreateUserOrLoginApple.mockRejectedValue(
      makeApiError(409),
    );

    const response = await comeBack("state=st&code=c");

    expect(locationOf(response)).toBe(
      "/app/lifecycle/util/user-already-exists",
    );
    expect(stateCleared(response)).toBe(true);
  });

  it("goes back to the login saying why the sign in failed", async () => {
    apiClient.application.initCreateUserOrLoginApple.mockRejectedValue(
      makeApiError(
        422,
        validationErrorBody(null, "Sign in with your password"),
      ),
    );

    expect(locationOf(await comeBack("state=st&code=c"))).toBe(
      `/app/lifecycle/login/local/login?authError=${encodeURIComponent("Sign in with your password")}`,
    );
  });

  it("fails on any other error", async () => {
    apiClient.application.initCreateUserOrLoginApple.mockRejectedValue(
      makeApiError(500),
    );

    await expect(comeBack("state=st&code=c")).rejects.toBeDefined();
  });
});
