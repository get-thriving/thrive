// @vitest-environment node
import { describe, expect, it, vi } from "vitest";
import {
  makeApiError,
  validationErrorBody,
} from "@jupiter/core/testing/api-error";
import { apiClient } from "@jupiter/core/testing/fake-api-client";
import { actionArgs } from "@jupiter/core/testing/route-args";
import { locationOf } from "@jupiter/core/testing/route-cases";

import { action } from "~/routes/app/lifecycle/util/local/reset-password";

vi.mock(
  "@jupiter/core/infra/api-clients.server",
  () => import("@jupiter/core/testing/fake-api-clients-server"),
);
vi.mock("~/logic/config.server", () => ({
  SERVICE_PROPERTIES: {
    sessionCookieSecure: true,
    sessionCookieSecret: "test-secret",
  },
}));

const PATH = "/app/lifecycle/util/local/reset-password";
const FORM = {
  emailAddress: "ada@example.com",
  recoveryToken: "rt-old",
  newPassword: "new-one",
  newPasswordRepeat: "new-one",
};

describe("resetting a password with the recovery token", () => {
  it("resets it, signs in and shows the new token without putting it in the address", async () => {
    apiClient.auth.resetPassword.mockResolvedValue({
      new_recovery_token: "rt-new",
    } as never);
    apiClient.application.loginLocal.mockResolvedValue({
      auth_token_ext: "token",
    } as never);

    const result = (await action(actionArgs(PATH, FORM))) as Response;

    expect(apiClient.auth.resetPassword).toHaveBeenCalledWith({
      email_address: "ada@example.com",
      recovery_token: "rt-old",
      new_password: "new-one",
      new_password_repeat: "new-one",
    });
    expect(apiClient.application.loginLocal).toHaveBeenCalledWith({
      email_address: "ada@example.com",
      password: "new-one",
    });
    expect(locationOf(result)).toBe(
      "/app/lifecycle/util/local/show-recovery-token",
    );
    const cookies = result.headers.getSetCookie();
    expect(cookies.some((c) => c.startsWith("_jupiter_session="))).toBe(true);
    expect(cookies.some((c) => c.startsWith("_jupiter_recovery_token="))).toBe(
      true,
    );
  });

  it("shows what the WebAPI refused", async () => {
    apiClient.auth.resetPassword.mockRejectedValue(
      makeApiError(422, validationErrorBody("recovery_token", "Wrong")),
    );

    expect(await action(actionArgs(PATH, FORM))).toMatchObject({
      theType: "some-error-no-data",
    });
  });
});
