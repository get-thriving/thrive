// @vitest-environment node
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import { apiClient } from "@jupiter/core/testing/fake-api-client";
import { loaderArgs } from "@jupiter/core/testing/route-args";
import { locationOf } from "@jupiter/core/testing/route-cases";
import { loadAppleOauthState } from "@jupiter/core/auth/sub/apple/oauth-state.server";

import { loader } from "~/routes/app/lifecycle/link/apple/prepare";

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

const PATH = "/app/lifecycle/link/apple/prepare";

describe("starting to link a Apple account", () => {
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
        "https://preview.example.com/app/lifecycle/link/apple/link-auth",
      callback_failure_url: "https://preview.example.com/app/workspace/account",
    });
  });

  it("comes back to a local WebUI by way of the ready page Apple knows", async () => {
    globalProperties.env = "local";

    await loader(loaderArgs(PATH));

    expect(apiClient.auth.authAppleGetAuthorisationUrl).toHaveBeenCalledWith(
      expect.objectContaining({
        ready_url: "https://app.example.com/app/lifecycle/init/apple/ready",
      }),
    );
  });
});
