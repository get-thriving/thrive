import { screen } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";
import {
  makeApiError,
  validationErrorBody,
} from "@jupiter/core/testing/api-error";
import { apiClient } from "@jupiter/core/testing/fake-api-client";
import { actionArgs } from "@jupiter/core/testing/route-args";
import { renderRoute } from "@jupiter/core/testing/render";
import {
  itExplainsLoadErrors,
  recordPosts,
} from "@jupiter/core/testing/route-page";
import { expectPost } from "@jupiter/core/testing/route-cases";
import { aUser } from "@jupiter/core/users/testing/user";
import { UserAuthMethod } from "@jupiter/webapi-client";
import { saveRecoveryToken } from "@jupiter/core/auth/recovery-token.server";

import { SERVICE_PROPERTIES } from "~/logic/config.server";
import * as page from "~/routes/app/workspace/account/password";

// Under happy-dom a Response hides its Set-Cookie, so the cookie is checked
// where it is made.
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

const PATH = "/app/workspace/account/password";

describe("the password page", () => {
  it("changes the password and goes back to the account", async () => {
    await expectPost(page.action, {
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
    const result = (await expectPost(page.action, {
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

    expect(saveRecoveryToken).toHaveBeenCalledWith(
      "rt-secret",
      SERVICE_PROPERTIES.sessionCookieSecure,
    );
    expect(result.headers.get("Location")).not.toContain("rt-secret");
    // The cookie goes only to the page itself, not to the data of it that a move
    // inside the app asks for.
    expect(result.headers.get("X-Remix-Reload-Document")).toBe("true");
  });

  it("shows what the WebAPI refused", async () => {
    apiClient.auth.changePassword.mockRejectedValue(
      makeApiError(422, validationErrorBody("current_password", "Wrong")),
    );

    expect(
      await page.action(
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

describe("the password page, shown", () => {
  function show(linked: UserAuthMethod[], verified = true) {
    const posts = recordPosts();
    const rendered = renderRoute(page, {
      path: PATH,
      loaderData: null,
      action: posts.action,
      topLevelInfo: {
        user: aUser({ verified }),
        userLinkedAuthMethods: linked,
      },
    });
    return { posts, ...rendered };
  }

  it("changes the password, given the one there is", async () => {
    const { posts, user } = show([UserAuthMethod.LOCAL]);

    await user.type(await screen.findByLabelText("Current Password"), "old");
    await user.type(screen.getByLabelText("New Password"), "new1");
    await user.type(screen.getByLabelText("New Password Repeat"), "new1");
    await user.click(screen.getByRole("button", { name: "Change Password" }));

    await expect
      .poll(() => posts.last())
      .toEqual({
        intent: "change-password",
        currentPassword: "old",
        newPassword: "new1",
        newPasswordRepeat: "new1",
      });
  });

  it("adds a password to an account that signs in otherwise", async () => {
    const { posts, user } = show([UserAuthMethod.GOOGLE]);

    await user.type(await screen.findByLabelText("New Password"), "new1");
    await user.type(screen.getByLabelText("New Password Repeat"), "new1");
    expect(screen.queryByLabelText("Current Password")).toBeNull();
    await user.click(screen.getByRole("button", { name: "Add Password" }));

    await expect
      .poll(() => posts.last())
      .toEqual({
        intent: "add-password",
        newPassword: "new1",
        newPasswordRepeat: "new1",
      });
  });

  it("asks to verify the email address before adding a password", async () => {
    show([UserAuthMethod.GOOGLE], false);

    expect(
      await screen.findByText(
        "Verify your email address before adding a password.",
      ),
    ).toBeTruthy();
    expect(screen.getByRole("button", { name: "Add Password" })).toBeDisabled();
  });

  itExplainsLoadErrors(page, {
    path: PATH,
    error: "There was an error changing the password! Please try again!",
  });
});
