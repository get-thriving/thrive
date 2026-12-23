// @vitest-environment node
import { describe, expect, it } from "vitest";

import {
  clearAppleOauthState,
  loadAppleOauthState,
  saveAppleOauthState,
} from "#/core/auth/sub/apple/oauth-state.server";
import { APPLE_OAUTH_STATE_COOKIE_NAME } from "#/core/infra/names";

function cookiePart(setCookie: string): string {
  return setCookie.split(";")[0];
}

describe("the Apple sign in state cookie", () => {
  it("keeps the state for the callback to compare", async () => {
    const setCookie = await saveAppleOauthState("the-state.sig", true);

    expect(await loadAppleOauthState(cookiePart(setCookie))).toBe(
      "the-state.sig",
    );
  });

  it("is host only, http only, short lived, and secure when asked", async () => {
    const secure = await saveAppleOauthState("s", true);
    const plain = await saveAppleOauthState("s", false);

    expect(secure.startsWith(`${APPLE_OAUTH_STATE_COOKIE_NAME}=`)).toBe(true);
    expect(secure).toContain("HttpOnly");
    expect(secure).toContain("SameSite=Lax");
    expect(secure).toContain("Max-Age=600");
    expect(secure).toContain("Secure");
    expect(secure).not.toContain("Domain");
    expect(plain).not.toContain("Secure");
  });

  it("is gone once cleared, and nothing without a cookie", async () => {
    expect(await clearAppleOauthState(true)).toContain("Max-Age=0");
    expect(await loadAppleOauthState(null)).toBeNull();
  });
});
