// @vitest-environment node
import { describe, expect, it, vi } from "vitest";
import { locationOf } from "@jupiter/core/testing/route-cases";
import { AUTH_TOKEN_NAME } from "@jupiter/core/infra/names";

import { getSession, commitSession } from "~/sessions";
import { logoutAndRedirectToLogin } from "~/routes/app/lifecycle/logout.server";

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

async function signedInRequest() {
  const session = await getSession(null);
  session.set(AUTH_TOKEN_NAME, TOKEN);
  const request = new Request("https://app.example.com/app/lifecycle/logout");
  request.headers.set("Cookie", (await commitSession(session)).split(";")[0]);
  return request;
}

describe("logging out", () => {
  it("ends the session and goes to the login page", async () => {
    const response = await logoutAndRedirectToLogin(await signedInRequest());

    expect(locationOf(response)).toBe("/app/lifecycle/login/local/login");
    const [sessionCookie] = response.headers.getSetCookie();
    expect(sessionCookie).toMatch(/Max-Age=0|Expires=Thu, 01 Jan 1970/);
    expect(await tokenSet(response)).toBeUndefined();
  });

  it("clears the OAuth states and the cookies once pinned to the host", async () => {
    const cookies = (
      await logoutAndRedirectToLogin(await signedInRequest())
    ).headers.getSetCookie();

    const legacy = cookies.filter((c) => c.includes("Domain=app.example.com"));
    expect(legacy).toHaveLength(3);
    for (const cookie of legacy) {
      expect(cookie).toContain("Max-Age=0");
      expect(cookie).toContain("Secure");
    }
    expect(cookies).toHaveLength(6);
  });
});
