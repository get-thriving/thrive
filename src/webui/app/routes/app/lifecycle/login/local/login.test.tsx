// @vitest-environment node
import { describe, expect, it, vi } from "vitest";
import {
  makeApiError,
  validationErrorBody,
} from "@jupiter/core/testing/api-error";
import { apiClient } from "@jupiter/core/testing/fake-api-client";
import { actionArgs, loaderArgs } from "@jupiter/core/testing/route-args";
import { expectPost, locationOf } from "@jupiter/core/testing/route-cases";
import { Hosting } from "@jupiter/webapi-client";
import { AUTH_TOKEN_NAME } from "@jupiter/core/infra/names";

import { getSession, commitSession } from "~/sessions";
import { action, loader } from "~/routes/app/lifecycle/login/local/login";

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

async function tokenSet(response: unknown) {
  const session = await getSession(
    (response as Response).headers.get("Set-Cookie"),
  );
  return session.get(AUTH_TOKEN_NAME);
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

    expect(await loader(loaderArgs(PATH))).toEqual({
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

    expect(locationOf(await loader(await withSession(loaderArgs(path))))).toBe(
      to,
    );
  });

  it("shows the form to one whose session is gone", async () => {
    apiClient.application.loadTopLevelInfo.mockResolvedValue({
      hosting: Hosting.SELF_HOSTED,
      needs_first_user: false,
    } as never);

    expect(await loader(await withSession(loaderArgs(PATH)))).toEqual({
      signUpNav: null,
    });
  });

  it("logs in and goes to the workspace", async () => {
    const result = await expectPost(action, {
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
          await action(actionArgs(`${PATH}?returnTo=${returnTo}`, FORM)),
        ),
      ).toBe(to);
    },
  );

  it("says why the login failed", async () => {
    apiClient.application.loginLocal.mockRejectedValue(
      makeApiError(422, validationErrorBody(null, "Invalid credentials")),
    );

    expect(await action(actionArgs(PATH, FORM))).toMatchObject({
      theType: "some-error-no-data",
      globalError: expect.stringContaining("Invalid credentials"),
    });
  });
});
