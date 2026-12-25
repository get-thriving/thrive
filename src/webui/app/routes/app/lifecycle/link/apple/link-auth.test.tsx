// @vitest-environment node
import { afterEach, describe, expect, it, vi } from "vitest";
import {
  makeApiError,
  validationErrorBody,
} from "@jupiter/core/testing/api-error";
import { apiClient } from "@jupiter/core/testing/fake-api-client";
import { loaderArgs } from "@jupiter/core/testing/route-args";
import { locationOf } from "@jupiter/core/testing/route-cases";
import { saveAppleOauthState } from "@jupiter/core/auth/sub/apple/oauth-state.server";

import { loader } from "~/routes/app/lifecycle/link/apple/link-auth";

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

const PATH = "/app/lifecycle/link/apple/link-auth";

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

describe("coming back from Apple to link the account", () => {
  afterEach(() => {
    globalProperties.env = "production";
  });

  it.each([
    ["no state was kept", "state=st&code=c", null],
    ["the state differs", "state=other&code=c", "st"],
  ])("refuses it when %s", async (_why, query, state) => {
    await expect(comeBack(query, state)).rejects.toMatchObject({ status: 401 });
    expect(apiClient.auth.linkApple).not.toHaveBeenCalled();
  });

  it("goes back to the account when Apple refused", async () => {
    expect(locationOf(await comeBack("state=st&error=access_denied"))).toBe(
      "/app/workspace/account",
    );
    expect(apiClient.auth.linkApple).not.toHaveBeenCalled();
  });

  it("refuses it without a code", async () => {
    await expect(comeBack("state=st")).rejects.toMatchObject({ status: 400 });
  });

  it("links the account and goes back to the account", async () => {
    apiClient.auth.linkApple.mockResolvedValue({} as never);

    const response = (await comeBack("state=st&code=c")) as Response;

    expect(locationOf(response)).toBe("/app/workspace/account");
    expect(response.headers.get("Set-Cookie")).toMatch(
      /Max-Age=0|Expires=Thu, 01 Jan 1970/,
    );
    expect(apiClient.auth.linkApple).toHaveBeenCalledWith({
      apple_auth_code: "c",
      callback_uri: "https://app.example.com/app/lifecycle/init/apple/ready",
      apple_user_json: null,
    });
  });

  it("exchanges the code for the ready page Apple sent the user back to", async () => {
    globalProperties.env = "local";
    apiClient.auth.linkApple.mockResolvedValue({} as never);

    await comeBack("state=st&code=c");

    expect(apiClient.auth.linkApple).toHaveBeenCalledWith(
      expect.objectContaining({
        callback_uri: "https://app.example.com/app/lifecycle/init/apple/ready",
      }),
    );
  });

  it("goes back to the account saying why the link failed", async () => {
    apiClient.auth.linkApple.mockRejectedValue(
      makeApiError(422, validationErrorBody(null, "Linked to another account")),
    );

    expect(locationOf(await comeBack("state=st&code=c"))).toBe(
      `/app/workspace/account?linkError=${encodeURIComponent("Linked to another account")}`,
    );
  });

  it("fails on any other error", async () => {
    apiClient.auth.linkApple.mockRejectedValue(makeApiError(500));

    await expect(comeBack("state=st&code=c")).rejects.toBeDefined();
  });
});
