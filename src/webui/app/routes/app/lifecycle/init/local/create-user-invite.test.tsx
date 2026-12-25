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
import { Hosting, InviteStatus } from "@jupiter/webapi-client";
import { AUTH_TOKEN_NAME } from "@jupiter/core/infra/names";

import { commitSession } from "~/sessions";
import * as page from "~/routes/app/lifecycle/init/local/create-user-invite";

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

const PATH = "/app/lifecycle/init/local/create-user-invite";
const FORM = {
  inviteId: "inv",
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

describe("signing up with an invite", () => {
  it("sends one signed in on to where they are in the lifecycle", async () => {
    instance({ user: { verified: false } });

    expect(locationOf(await page.loader(loaderArgs(PATH)))).toBe(
      "/app/lifecycle/email-verification/verify",
    );
  });

  it("sends one away from an instance that has no invites", async () => {
    instance({ hosting: Hosting.HOSTED_GLOBAL });

    expect(
      locationOf(await page.loader(loaderArgs(`${PATH}?invite=inv`))),
    ).toBe("/app/lifecycle/init/local/create-user");
  });

  it.each(["", "?invite=%20"])(
    "asks for an invite when the link has none: %j",
    async (query) => {
      instance({});

      expect(await page.loader(loaderArgs(`${PATH}${query}`))).toEqual({
        inviteId: "",
        invite: null,
        problem:
          "This page needs an invite. Ask an admin of the instance for one.",
      });
    },
  );

  it("shows who sent the invite", async () => {
    instance({});
    apiClient.application.initLoadUserInvite.mockResolvedValue({
      email_address: "bob@example.com",
      invited_by_name: "Ada",
      invited_by_email_address: "ada@example.com",
      status: InviteStatus.PENDING,
    } as never);

    expect(await page.loader(loaderArgs(`${PATH}?invite=inv`))).toEqual({
      inviteId: "inv",
      invite: {
        emailAddress: "bob@example.com",
        invitedByName: "Ada",
        invitedByEmailAddress: "ada@example.com",
        note: null,
      },
      problem: null,
    });
    expect(apiClient.application.initLoadUserInvite).toHaveBeenCalledWith({
      invite_external_id: "inv",
    });
  });

  it.each([
    [InviteStatus.USED, /already used/],
    [InviteStatus.EXPIRED, /expired/],
    [InviteStatus.REVOKED, /revoked/],
  ])(
    "says the invite cannot be used when it is %s",
    async (status, problem) => {
      instance({});
      apiClient.application.initLoadUserInvite.mockResolvedValue({
        status,
        note: "Hi",
      } as never);

      const result = (await page.loader(loaderArgs(`${PATH}?invite=inv`))) as {
        problem: string;
      };

      expect(result.problem).toMatch(problem);
    },
  );

  it.each([404, 422])(
    "says an invite the WebAPI answers %s for does not exist",
    async (status) => {
      instance({});
      apiClient.application.initLoadUserInvite.mockRejectedValue(
        makeApiError(status),
      );

      expect(await page.loader(loaderArgs(`${PATH}?invite=nope`))).toEqual({
        inviteId: "nope",
        invite: null,
        problem: "This invite does not exist. Check the link you were sent.",
      });
    },
  );

  it("fails on any other error", async () => {
    instance({});
    apiClient.application.initLoadUserInvite.mockRejectedValue(
      makeApiError(500),
    );

    await expect(
      page.loader(loaderArgs(`${PATH}?invite=inv`)),
    ).rejects.toBeDefined();
  });

  it("signs them up and in, and goes to verify their email", async () => {
    const result = await expectPost(page.action, {
      path: PATH,
      form: FORM,
      calls: "application.initCreateUserInvite",
      with: {
        invite_external_id: "inv",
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
    apiClient.application.initCreateUserInvite.mockRejectedValue(
      makeApiError(409),
    );

    expect(locationOf(await page.action(actionArgs(PATH, FORM)))).toBe(
      "/app/lifecycle/util/user-already-exists",
    );
  });

  it("says what is wrong with the form", async () => {
    apiClient.application.initCreateUserInvite.mockRejectedValue(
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

describe("signing up with an invite, shown", () => {
  const INVITE = {
    emailAddress: "ada@example.com",
    invitedByName: "Grace",
    invitedByEmailAddress: "grace@example.com",
    note: "Welcome aboard.",
  };

  function show(
    loaderData: object = { inviteId: "inv", invite: INVITE, problem: null },
    answer?: object,
  ) {
    const posts = recordPosts(answer);
    const rendered = renderRoute(page, {
      path: `${PATH}?invite=inv`,
      loaderData,
      action: posts.action,
    });
    return { posts, ...rendered };
  }

  it("says who invited them, and signs them up for the invited address", async () => {
    const { posts, user } = show();

    expect(await screen.findByText(/You were invited by Grace/u)).toBeTruthy();
    expect(screen.getByText("Welcome aboard.")).toBeTruthy();
    expect(
      (screen.getByLabelText("Your Email Address") as HTMLInputElement).value,
    ).toBe("ada@example.com");
    await user.type(screen.getByLabelText("Your Name"), "Ada");
    await user.type(screen.getByLabelText("Password"), "secret");
    await user.type(screen.getByLabelText("Password Repeat"), "secret");
    await user.click(screen.getByRole("button", { name: "Create" }));

    await expect
      .poll(() => posts.last())
      .toEqual({
        intent: "create",
        inviteId: "inv",
        userEmailAddress: "ada@example.com",
        userName: "Ada",
        authPassword: "secret",
        authPasswordRepeat: "secret",
      });
  });

  it("says what is wrong with what was filled in", async () => {
    const { user } = show(undefined, {
      theType: "some-error-no-data",
      globalError: "Something is off.",
      fieldErrors: {},
    });

    await user.click(await screen.findByRole("button", { name: "Create" }));

    expect(await screen.findByText("Something is off.")).toBeTruthy();
  });

  it("says what is wrong with the invite, and takes no sign-up for it", async () => {
    show({
      inviteId: "inv",
      invite: null,
      problem: "This invite does not exist. Check the link you were sent.",
    });

    expect(
      await screen.findByText(
        "This invite does not exist. Check the link you were sent.",
      ),
    ).toBeTruthy();
    expect(screen.queryByLabelText("Your Name")).toBeNull();
    expect(screen.queryByRole("button", { name: "Create" })).toBeNull();
  });

  itExplainsLoadErrors(page, {
    path: PATH,
    error: "There was an error creating your account! Please try again!",
  });
});
