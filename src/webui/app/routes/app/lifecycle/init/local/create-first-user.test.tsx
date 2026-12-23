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

import { getSession } from "~/sessions";
import {
  action,
  loader,
} from "~/routes/app/lifecycle/init/local/create-first-user";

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

    expect(locationOf(await loader(loaderArgs(PATH)))).toBe(
      "/app/lifecycle/email-verification/verify",
    );
  });

  it("shows the form while the instance has no user", async () => {
    instance({ needs_first_user: true });

    expect(await loader(loaderArgs(PATH))).toEqual({});
  });

  it("sends one away once the instance has its first user", async () => {
    instance({ needs_first_user: false });

    expect(locationOf(await loader(loaderArgs(PATH)))).toBe(
      "/app/lifecycle/login/local/login",
    );
  });

  it("signs them up and in, and goes to verify their email", async () => {
    const result = await expectPost(action, {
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

    expect(locationOf(await action(actionArgs(PATH, FORM)))).toBe(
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

    expect(await action(actionArgs(PATH, FORM))).toMatchObject({
      theType: "some-error-no-data",
    });
  });
});
