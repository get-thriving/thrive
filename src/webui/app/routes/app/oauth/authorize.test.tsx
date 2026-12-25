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
import { PkceCodeChallengeMethod } from "@jupiter/webapi-client";
import { AUTH_TOKEN_NAME } from "@jupiter/core/infra/names";

import * as page from "~/routes/app/oauth/authorize";
import { commitSession, getSession } from "~/sessions";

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

const QUERY = new URLSearchParams({
  client_id: "claude",
  redirect_uri: "https://claude.ai/api/mcp/auth_callback",
  resource: "https://mcp.example.com",
  code_challenge: "chal",
  code_challenge_method: PkceCodeChallengeMethod.S256,
  state: "st",
}).toString();
const PATH = `/app/oauth/authorize?${QUERY}`;

async function signedIn(args: ReturnType<typeof loaderArgs>) {
  const session = await getSession(null);
  session.set(AUTH_TOKEN_NAME, { auth_token_str: "t" });
  args.request.headers.set(
    "Cookie",
    (await commitSession(session)).split(";")[0],
  );
  return args;
}

describe("letting an app act for one", () => {
  it("asks one signed in whether to let the app in", async () => {
    apiClient.application.loadTopLevelInfo.mockResolvedValue({
      user: { email_address: "ada@example.com" },
    } as never);

    expect(await page.loader(await signedIn(loaderArgs(PATH)))).toMatchObject({
      request: { client_id: "claude", state: "st" },
      emailAddress: "ada@example.com",
    });
  });

  it("sends one not signed in to log in first, and back here", async () => {
    expect(locationOf(await page.loader(loaderArgs(PATH)))).toBe(
      `/app/lifecycle/login/local/login?returnTo=${encodeURIComponent(PATH)}`,
    );
    expect(apiClient.application.loadTopLevelInfo).not.toHaveBeenCalled();
  });

  it("sends one whose session is gone to log in", async () => {
    apiClient.application.loadTopLevelInfo.mockResolvedValue({} as never);

    expect(
      locationOf(await page.loader(await signedIn(loaderArgs(PATH)))),
    ).toMatch(/^\/app\/lifecycle\/login\/local\/login\?returnTo=/);
  });

  it("refuses a request that is not a whole one", async () => {
    await expect(
      page.loader(loaderArgs("/app/oauth/authorize?client_id=claude")),
    ).rejects.toMatchObject({
      status: 400,
    });
  });

  it("goes back to the app with a code and its state once allowed", async () => {
    const result = await expectPost(page.action, {
      path: `${PATH}&issuer=${encodeURIComponent("https://app.example.com")}`,
      form: { intent: "allow" },
      calls: "auth.oAuthGrantCreate",
      with: {
        client_id: "claude",
        redirect_uri: "https://claude.ai/api/mcp/auth_callback",
        resource: "https://mcp.example.com",
        code_challenge: "chal",
        code_challenge_method: PkceCodeChallengeMethod.S256,
      },
      returns: { code: "code-1" },
      to: "https://claude.ai/api/mcp/auth_callback?code=code-1&state=st&iss=https%3A%2F%2Fapp.example.com",
    });

    expect(result).toBeInstanceOf(Response);
  });

  it("makes no code when refused", async () => {
    expect(await page.action(actionArgs(PATH, { intent: "deny" }))).toEqual({
      denied: true,
    });
    expect(apiClient.auth.oAuthGrantCreate).not.toHaveBeenCalled();
  });

  it("goes nowhere when the WebAPI refuses where the code would go", async () => {
    apiClient.auth.oAuthGrantCreate.mockRejectedValue(
      makeApiError(
        422,
        validationErrorBody(null, "Redirect URI is not allowed"),
      ),
    );

    expect(
      await page.action(actionArgs(PATH, { intent: "allow" })),
    ).toMatchObject({
      theType: "some-error-no-data",
    });
  });
});

describe("letting an app act for one, shown", () => {
  function show(answer?: object) {
    const posts = recordPosts(answer);
    const rendered = renderRoute(page, {
      path: PATH,
      pattern: "/app/oauth/authorize",
      loaderData: {
        request: { client_id: "claude" },
        emailAddress: "ada@example.com",
      },
      action: posts.action,
    });
    return { posts, ...rendered };
  }

  it("says which app asks to act as whom, and posts the answer", async () => {
    const { posts, user } = show();

    expect(await screen.findByText("claude")).toBeTruthy();
    expect(screen.getByText("ada@example.com")).toBeTruthy();
    await user.click(screen.getByRole("button", { name: "Allow" }));

    await expect.poll(() => posts.last()).toEqual({ intent: "allow" });
  });

  it("says nothing was shared once refused", async () => {
    const { user } = show({ denied: true });

    await user.click(await screen.findByRole("button", { name: "Deny" }));

    expect(
      await screen.findByText("Nothing was shared. You can close this window."),
    ).toBeTruthy();
  });

  itExplainsLoadErrors(page, {
    path: PATH,
    error: "There was an error connecting to Thrive! Please try again!",
  });
});
