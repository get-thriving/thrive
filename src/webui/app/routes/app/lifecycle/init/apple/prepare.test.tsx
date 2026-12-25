// @vitest-environment node
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import { apiClient } from "@jupiter/core/testing/fake-api-client";
import { loaderArgs } from "@jupiter/core/testing/route-args";
import { locationOf } from "@jupiter/core/testing/route-cases";
import { loadAppleOauthState } from "@jupiter/core/auth/sub/apple/oauth-state.server";

import { loader } from "~/routes/app/lifecycle/init/apple/prepare";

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

const PATH = "/app/lifecycle/init/apple/prepare";
const AUTHORIZE = "/app/oauth/authorize?client_id=c&state=s";

describe("starting to sign in with Apple", () => {
  beforeEach(() => {
    apiClient.auth.authAppleGetAuthorisationUrl.mockResolvedValue({
      authorisation_url: "https://apple.example.com/auth?state=st",
      state: "st",
    } as never);
  });

  afterEach(() => {
    globalProperties.env = "production";
  });

  it("goes to Apple, keeping the state it will come back with", async () => {
    const response = (await loader(loaderArgs(PATH))) as Response;

    expect(locationOf(response)).toBe(
      "https://apple.example.com/auth?state=st",
    );
    expect(await loadAppleOauthState(response.headers.get("Set-Cookie"))).toBe(
      "st",
    );
    expect(apiClient.auth.authAppleGetAuthorisationUrl).toHaveBeenCalledWith({
      ready_url: "https://app.example.com/app/lifecycle/init/apple/ready",
      callback_success_url:
        "https://preview.example.com/app/lifecycle/init/apple/create-or-login-user",
      callback_failure_url:
        "https://preview.example.com/app/lifecycle/login/local/login",
    });
  });

  it("comes back to a local WebUI by way of the hosted ready page", async () => {
    globalProperties.env = "local";

    await loader(loaderArgs(PATH));

    expect(apiClient.auth.authAppleGetAuthorisationUrl).toHaveBeenCalledWith(
      expect.objectContaining({
        ready_url: "https://app.example.com/app/lifecycle/init/apple/ready",
      }),
    );
  });

  it("carries the way back to an app's authorization both ways", async () => {
    await loader(
      loaderArgs(`${PATH}?returnTo=${encodeURIComponent(AUTHORIZE)}`),
    );

    const returnTo = `returnTo=${encodeURIComponent(AUTHORIZE)}`;
    expect(apiClient.auth.authAppleGetAuthorisationUrl).toHaveBeenCalledWith(
      expect.objectContaining({
        callback_success_url: `https://preview.example.com/app/lifecycle/init/apple/create-or-login-user?${returnTo}`,
        callback_failure_url: `https://preview.example.com/app/lifecycle/login/local/login?${returnTo}`,
      }),
    );
  });

  it("carries no way back to anywhere else", async () => {
    await loader(
      loaderArgs(
        `${PATH}?returnTo=${encodeURIComponent("https://evil.example.com")}`,
      ),
    );

    expect(apiClient.auth.authAppleGetAuthorisationUrl).toHaveBeenCalledWith(
      expect.objectContaining({
        callback_success_url:
          "https://preview.example.com/app/lifecycle/init/apple/create-or-login-user",
      }),
    );
  });
});
