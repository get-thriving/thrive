import { screen } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";
import {
  makeApiError,
  validationErrorBody,
} from "@jupiter/core/testing/api-error";
import { apiClient } from "@jupiter/core/testing/fake-api-client";
import { actionArgs, loaderArgs } from "@jupiter/core/testing/route-args";
import { renderRoute } from "@jupiter/core/testing/render";
import {
  itExplainsLoadErrors,
  recordPosts,
} from "@jupiter/core/testing/route-page";
import { expectPost, locationOf } from "@jupiter/core/testing/route-cases";
import { Hosting } from "@jupiter/webapi-client";
import { AUTH_TOKEN_NAME } from "@jupiter/core/infra/names";

import { commitSession } from "~/sessions";
import * as page from "~/routes/app/lifecycle/init/local/create-first-user";

// Under the DOM the tests run in, a response hides its Set-Cookie: what is
// put in the session is read from the session the page commits instead.
vi.mock("~/sessions", async (importOriginal) => {
  const actual = await importOriginal<typeof import("~/sessions")>();
  return { ...actual, commitSession: vi.fn(actual.commitSession) };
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

const TOKEN = { auth_token_str: "t" };

async function tokenSet(_response: unknown) {
  const session = vi.mocked(commitSession).mock.lastCall?.[0];
  return session?.get(AUTH_TOKEN_NAME);
}

const PATH = "/app/lifecycle/init/local/create-first-user";
const FORM = {
  userEmailAddress: "ada@example.com",
  userName: "Ada",
  authPassword: "secret",
  authPasswordRepeat: "secret",
};

function instance(overrides: Record<string, unknown>) {
  apiClient.application.loadTopLevelInfo.mockResolvedValue({
    hosting: Hosting.SELF_HOSTED,
    needs_first_user: false,
    ...overrides,
  } as never);
}

describe("setting up an instance's first user", () => {
  it("sends one signed in on to where they are in the lifecycle", async () => {
    instance({ user: { verified: false } });

    expect(locationOf(await page.loader(loaderArgs(PATH)))).toBe(
      "/app/lifecycle/email-verification/verify",
    );
  });

  it("shows the form while the instance has no user", async () => {
    instance({ needs_first_user: true });

    expect(await page.loader(loaderArgs(PATH))).toEqual({});
  });

  it("sends one away once the instance has its first user", async () => {
    instance({ needs_first_user: false });

    expect(locationOf(await page.loader(loaderArgs(PATH)))).toBe(
      "/app/lifecycle/login/local/login",
    );
  });

  it("signs them up and in, and goes to verify their email", async () => {
    const result = await expectPost(page.action, {
      path: PATH,
      form: FORM,
      calls: "application.initCreateFirstUser",
      with: {
        user_email_address: "ada@example.com",
        user_name: "Ada",
        auth_password: "secret",
        auth_password_repeat: "secret",
      },
      returns: { auth_token_ext: TOKEN },
      to: "/app/lifecycle/email-verification/verify",
    });

    expect(await tokenSet(result)).toEqual(TOKEN);
  });

  it("says the account is unavailable for an email whose account was closed", async () => {
    apiClient.application.initCreateFirstUser.mockRejectedValue(
      makeApiError(409),
    );

    expect(locationOf(await page.action(actionArgs(PATH, FORM)))).toBe(
      "/app/lifecycle/util/user-already-exists",
    );
  });

  it("says what is wrong with the form", async () => {
    apiClient.application.initCreateFirstUser.mockRejectedValue(
      makeApiError(
        422,
        validationErrorBody("auth_password_repeat", "Passwords differ"),
      ),
    );

    expect(await page.action(actionArgs(PATH, FORM))).toMatchObject({
      theType: "some-error-no-data",
    });
  });
});

describe("setting up an instance's first user, shown", () => {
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
      "Your Email Address": "ada@example.com",
      "Your Name": "Ada",
      Password: "secret",
      "Password Repeat": "secret",
    });
    await user.click(screen.getByRole("button", { name: "Create" }));

    await expect
      .poll(() => posts.last())
      .toEqual({
        intent: "create",
        userEmailAddress: "ada@example.com",
        userName: "Ada",
        authPassword: "secret",
        authPasswordRepeat: "secret",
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

    await user.click(await screen.findByRole("button", { name: "Create" }));

    expect(await screen.findByText("Something is off.")).toBeTruthy();
  });

  itExplainsLoadErrors(page, {
    path: PATH,
    error: "There was an error creating your account! Please try again!",
  });
});
