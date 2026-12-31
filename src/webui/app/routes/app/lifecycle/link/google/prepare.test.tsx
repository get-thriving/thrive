// @vitest-environment node
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import { apiClient } from "@jupiter/core/testing/fake-api-client";
import { loaderArgs } from "@jupiter/core/testing/route-args";
import { locationOf } from "@jupiter/core/testing/route-cases";
import { loadGoogleOauthState } from "@jupiter/core/auth/sub/google/oauth-state.server";

import { loader } from "~/routes/app/lifecycle/link/google/prepare";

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

const PATH = "/app/lifecycle/link/google/prepare";

describe("starting to link a Google account", () => {
  beforeEach(() => {
    apiClient.auth.authGoogleGetAuthorisationUrl.mockResolvedValue({
      authorisation_url: "https://google.example.com/auth?state=st",
      state: "st",
    } as never);
  });

  afterEach(() => {
    globalProperties.env = "production";
  });

  it("goes to Google, keeping the state it will come back with", async () => {
    const response = (await loader(loaderArgs(PATH))) as Response;

    expect(locationOf(response)).toBe(
      "https://google.example.com/auth?state=st",
    );
    expect(await loadGoogleOauthState(response.headers.get("Set-Cookie"))).toBe(
      "st",
    );
    expect(apiClient.auth.authGoogleGetAuthorisationUrl).toHaveBeenCalledWith({
      ready_url: "https://app.example.com/app/lifecycle/init/google/ready",
      callback_success_url:
        "https://preview.example.com/app/lifecycle/link/google/link-auth",
      callback_failure_url: "https://preview.example.com/app/workspace/account",
    });
  });

  it("comes back to a local WebUI by way of the ready page Google knows", async () => {
    globalProperties.env = "local";

    await loader(loaderArgs(PATH));

    expect(apiClient.auth.authGoogleGetAuthorisationUrl).toHaveBeenCalledWith(
      expect.objectContaining({
        ready_url:
          "https://preview.example.com/app/lifecycle/init/google/ready",
      }),
    );
  });
});
