import { screen } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";
import {
  makeApiError,
  validationErrorBody,
} from "@jupiter/core/testing/api-error";
import { apiClient } from "@jupiter/core/testing/fake-api-client";
import { actionArgs } from "@jupiter/core/testing/route-args";
import { renderRoute } from "@jupiter/core/testing/render";
import { recordPosts } from "@jupiter/core/testing/route-page";
import { locationOf } from "@jupiter/core/testing/route-cases";
import { saveRecoveryToken } from "@jupiter/core/auth/recovery-token.server";
import { AUTH_TOKEN_NAME } from "@jupiter/core/infra/names";

import { SERVICE_PROPERTIES } from "~/logic/config.server";
import { commitSession } from "~/sessions";
import * as page from "~/routes/app/lifecycle/util/local/reset-password";

// Under the DOM the tests run in, a response hides its Set-Cookie: the
// cookies are checked where they are made.
vi.mock("~/sessions", async (importOriginal) => {
  const actual = await importOriginal<typeof import("~/sessions")>();
  return { ...actual, commitSession: vi.fn(actual.commitSession) };
});
vi.mock("@jupiter/core/auth/recovery-token.server", async (importOriginal) => {
  const actual =
    await importOriginal<
      typeof import("@jupiter/core/auth/recovery-token.server")
    >();
  return { ...actual, saveRecoveryToken: vi.fn(actual.saveRecoveryToken) };
});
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

    const result = (await page.action(actionArgs(PATH, FORM))) as Response;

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
    // The cookie goes only to the page itself, not to the data of it that a move
    // inside the app asks for.
    expect(result.headers.get("X-Remix-Reload-Document")).toBe("true");
    const session = vi.mocked(commitSession).mock.lastCall?.[0];
    expect(session?.get(AUTH_TOKEN_NAME)).toBe("token");
    expect(saveRecoveryToken).toHaveBeenCalledWith(
      "rt-new",
      SERVICE_PROPERTIES.sessionCookieSecure,
    );
  });

  it("shows what the WebAPI refused", async () => {
    apiClient.auth.resetPassword.mockRejectedValue(
      makeApiError(422, validationErrorBody("recovery_token", "Wrong")),
    );

    expect(await page.action(actionArgs(PATH, FORM))).toMatchObject({
      theType: "some-error-no-data",
    });
  });
});

describe("resetting a password with the recovery token, shown", () => {
  async function fill(
    user: { type: (element: Element, text: string) => Promise<void> },
    values: Record<string, string>,
  ) {
    await screen.findByLabelText(Object.keys(values)[0]);
    for (const [label, value] of Object.entries(values)) {
      await user.type(screen.getByLabelText(label), value);
    }
  }

  it("posts what is filled in", async () => {
    const posts = recordPosts();
    const { user } = renderRoute(page, {
      path: PATH,
      loaderData: {},
      action: posts.action,
    });

    await fill(user, {
      "Email Address": "ada@example.com",
      "Recovery Token": "rt-old",
      "New Password": "new-one",
      "Repeat New Password": "new-one",
    });
    await user.click(screen.getByRole("button", { name: "Reset Password" }));

    await expect
      .poll(() => posts.last())
      .toEqual({
        intent: "reset",
        emailAddress: "ada@example.com",
        recoveryToken: "rt-old",
        newPassword: "new-one",
        newPasswordRepeat: "new-one",
      });
  });

  it("says what is wrong with what was filled in", async () => {
    const { user } = renderRoute(page, {
      path: PATH,
      loaderData: {},
      action: recordPosts({
        theType: "some-error-no-data",
        globalError: "Something is off.",
        fieldErrors: {},
      }).action,
    });

    await user.click(
      await screen.findByRole("button", { name: "Reset Password" }),
    );

    expect(await screen.findByText("Something is off.")).toBeTruthy();
  });
});
