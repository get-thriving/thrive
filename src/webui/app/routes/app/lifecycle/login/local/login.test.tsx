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

import { getSession, commitSession } from "~/sessions";
import * as page from "~/routes/app/lifecycle/login/local/login";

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

const PATH = "/app/lifecycle/login/local/login";
const AUTHORIZE = "/app/oauth/authorize?client_id=c&state=s";
const FORM = { emailAddress: "ada@example.com", password: "secret" };

async function withSession(args: ReturnType<typeof loaderArgs>) {
  const session = await getSession(null);
  session.set(AUTH_TOKEN_NAME, TOKEN);
  args.request.headers.set(
    "Cookie",
    (await commitSession(session)).split(";")[0],
  );
  return args;
}

describe("logging in", () => {
  it("shows the login form with the way to sign up", async () => {
    apiClient.application.loadTopLevelInfo.mockResolvedValue({
      hosting: Hosting.HOSTED_GLOBAL,
      needs_first_user: false,
    } as never);

    expect(await page.loader(loaderArgs(PATH))).toEqual({
      signUpNav: {
        text: "New Workspace",
        link: "/app/lifecycle/init/local/create-user",
      },
    });
  });

  it.each([
    [PATH, "/app/workspace"],
    [`${PATH}?returnTo=${encodeURIComponent(AUTHORIZE)}`, AUTHORIZE],
  ])("sends one already in from %s on to %s", async (path, to) => {
    apiClient.application.loadTopLevelInfo.mockResolvedValue({
      user: { ref_id: "ada" },
    } as never);

    expect(
      locationOf(await page.loader(await withSession(loaderArgs(path)))),
    ).toBe(to);
  });

  it("shows the form to one whose session is gone", async () => {
    apiClient.application.loadTopLevelInfo.mockResolvedValue({
      hosting: Hosting.SELF_HOSTED,
      needs_first_user: false,
    } as never);

    expect(await page.loader(await withSession(loaderArgs(PATH)))).toEqual({
      signUpNav: null,
    });
  });

  it("logs in and goes to the workspace", async () => {
    const result = await expectPost(page.action, {
      path: PATH,
      form: FORM,
      calls: "application.loginLocal",
      with: { email_address: "ada@example.com", password: "secret" },
      returns: { auth_token_ext: TOKEN },
      to: "/app/workspace",
    });

    expect(await tokenSet(result)).toEqual(TOKEN);
  });

  it.each([
    [encodeURIComponent(AUTHORIZE), AUTHORIZE],
    [encodeURIComponent("https://evil.example.com/"), "/app/workspace"],
    [encodeURIComponent("/app/oauth/authorize/../../evil"), "/app/workspace"],
  ])(
    "goes back only to an app's authorization after it: %s",
    async (returnTo, to) => {
      apiClient.application.loginLocal.mockResolvedValue({
        auth_token_ext: TOKEN,
      } as never);

      expect(
        locationOf(
          await page.action(actionArgs(`${PATH}?returnTo=${returnTo}`, FORM)),
        ),
      ).toBe(to);
    },
  );

  it("says why the login failed", async () => {
    apiClient.application.loginLocal.mockRejectedValue(
      makeApiError(422, validationErrorBody(null, "Invalid credentials")),
    );

    expect(await page.action(actionArgs(PATH, FORM))).toMatchObject({
      theType: "some-error-no-data",
      globalError: expect.stringContaining("Invalid credentials"),
    });
  });
});

describe("logging in, shown", () => {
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
      loaderData: { signUpNav: null },
      action: posts.action,
    });

    await fill(user, {
      "Email Address": "ada@example.com",
      Password: "secret",
    });
    await user.click(screen.getByRole("button", { name: "Login" }));

    await expect
      .poll(() => posts.last())
      .toEqual({
        intent: "login",
        emailAddress: "ada@example.com",
        password: "secret",
      });
  });

  it("says what is wrong with what was filled in", async () => {
    const { user } = renderRoute(page, {
      path: PATH,
      loaderData: { signUpNav: null },
      action: recordPosts({
        theType: "some-error-no-data",
        globalError: "Something is off.",
        fieldErrors: {},
      }).action,
    });

    await user.click(await screen.findByRole("button", { name: "Login" }));

    expect(await screen.findByText("Something is off.")).toBeTruthy();
  });

  it("says why signing in with a provider failed, and links to signing up where one can", async () => {
    renderRoute(page, {
      path: `${PATH}?authError=${encodeURIComponent("The provider said no.")}`,
      loaderData: {
        signUpNav: {
          text: "New Account",
          link: "/app/lifecycle/init/local/create-user",
        },
      },
    });

    expect(await screen.findByText("The provider said no.")).toBeTruthy();
    expect(screen.getAllByText("New Account").length).toBeGreaterThan(0);
  });

  itExplainsLoadErrors(page, {
    path: PATH,
    error: "There was an error logging in! Please try again!",
  });
});
