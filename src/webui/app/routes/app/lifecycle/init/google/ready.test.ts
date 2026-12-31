// @vitest-environment node
import { ApiError } from "@jupiter/webapi-client";
import { apiClient } from "@jupiter/core/testing/fake-api-client";
import { loaderArgs } from "@jupiter/core/testing/route-args";
import { describe, expect, it, vi } from "vitest";

import { loader } from "~/routes/app/lifecycle/init/google/ready";

vi.mock(
  "@jupiter/core/infra/api-clients.server",
  () => import("@jupiter/core/testing/fake-api-clients-server"),
);
vi.mock("@jupiter/core/config-server", () => ({
  GLOBAL_PROPERTIES: {
    env: "production",
    hostedGlobalWebUiUrl: "https://app.example.com",
    globalHostedInfraRoot: "onrender.com",
  },
}));
vi.mock("~/logic/config.server", () => ({
  SERVICE_PROPERTIES: { webUiUrl: "http://localhost:10020" },
}));

const PATH = "/app/lifecycle/init/google/ready";
const SUCCESS = "https://jupiter-webui-x.onrender.com/app/success";
const FAILURE = "https://jupiter-webui-x.onrender.com/app/login";

function ready(params: Record<string, string>) {
  return loader(loaderArgs(`${PATH}?${new URLSearchParams(params)}`));
}

function stateChecksOut(success = SUCCESS, failure = FAILURE) {
  apiClient.auth.authGoogleCheckRedirectState.mockResolvedValue({
    callback_success_url: success,
    callback_failure_url: failure,
  });
}

function refused(response: unknown) {
  expect(response).toBeInstanceOf(Response);
  expect((response as Response).status).toBe(401);
}

describe("the Google ready route", () => {
  it("sends the code on to the callback of a state we signed", async () => {
    stateChecksOut();

    const response = await ready({ state: "s.sig", code: "the-code" });

    expect(apiClient.auth.authGoogleCheckRedirectState).toHaveBeenCalledWith({
      state: "s.sig",
    });
    expect(response.status).toBe(302);
    const location = new URL(response.headers.get("Location") ?? "");
    expect(`${location.origin}${location.pathname}`).toBe(SUCCESS);
    expect(location.searchParams.get("code")).toBe("the-code");
    expect(location.searchParams.get("state")).toBe("s.sig");
  });

  it("sends a refused sign in to the failure callback", async () => {
    stateChecksOut();

    const response = await ready({ state: "s.sig", error: "access_denied" });

    expect(response.headers.get("Location")).toBe(FAILURE);
  });

  it("refuses a state we did not sign", async () => {
    apiClient.auth.authGoogleCheckRedirectState.mockRejectedValue(
      new ApiError(
        { method: "POST", url: "/" },
        { url: "/", ok: false, status: 422, statusText: "", body: {} },
        "Not ours",
      ),
    );

    refused(await ready({ state: "forged", code: "c" }).catch((e) => e));
  });

  it("refuses a signed state with a callback that is not ours", async () => {
    stateChecksOut("https://evil.example.org/steal");

    refused(await ready({ state: "s.sig", code: "c" }).catch((e) => e));
  });

  it("lets any other failure of the WebAPI through", async () => {
    apiClient.auth.authGoogleCheckRedirectState.mockRejectedValue(
      new Error("down"),
    );

    await expect(ready({ state: "s.sig", code: "c" })).rejects.toThrow("down");
  });
});
