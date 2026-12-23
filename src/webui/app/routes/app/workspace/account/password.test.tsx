// @vitest-environment node
import { describe, expect, it, vi } from "vitest";
import {
  makeApiError,
  validationErrorBody,
} from "@jupiter/core/testing/api-error";
import { apiClient } from "@jupiter/core/testing/fake-api-client";
import { actionArgs } from "@jupiter/core/testing/route-args";
import { expectPost } from "@jupiter/core/testing/route-cases";

import { action } from "~/routes/app/workspace/account/password";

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

const PATH = "/app/workspace/account/password";

describe("the password page", () => {
  it("changes the password and goes back to the account", async () => {
    await expectPost(action, {
      path: PATH,
      form: {
        intent: "change-password",
        currentPassword: "old",
        newPassword: "new-one",
        newPasswordRepeat: "new-one",
      },
      calls: "auth.changePassword",
      with: {
        current_password: "old",
        new_password: "new-one",
        new_password_repeat: "new-one",
      },
      to: "/app/workspace/account",
    });
  });

  it("adds a password and shows the new recovery token without putting it in the address", async () => {
    const result = (await expectPost(action, {
      path: PATH,
      form: {
        intent: "add-password",
        newPassword: "new-one",
        newPasswordRepeat: "new-one",
      },
      calls: "auth.addLocalAuth",
      with: { new_password: "new-one", new_password_repeat: "new-one" },
      returns: { new_recovery_token: "rt-secret" },
      to: "/app/lifecycle/util/local/show-recovery-token",
    })) as Response;

    expect(result.headers.get("Set-Cookie")).toMatch(
      /^_jupiter_recovery_token=/u,
    );
    expect(result.headers.get("Location")).not.toContain("rt-secret");
  });

  it("shows what the WebAPI refused", async () => {
    apiClient.auth.changePassword.mockRejectedValue(
      makeApiError(422, validationErrorBody("current_password", "Wrong")),
    );

    expect(
      await action(
        actionArgs(PATH, {
          intent: "change-password",
          currentPassword: "bad",
          newPassword: "n",
          newPasswordRepeat: "n",
        }),
      ),
    ).toMatchObject({ theType: "some-error-no-data" });
  });
});
