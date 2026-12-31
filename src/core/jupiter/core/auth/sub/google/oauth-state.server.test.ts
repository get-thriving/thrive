// @vitest-environment node
import { describe, expect, it } from "vitest";

import {
  clearGoogleOauthState,
  loadGoogleOauthState,
  saveGoogleOauthState,
} from "#/core/auth/sub/google/oauth-state.server";
import { GOOGLE_OAUTH_STATE_COOKIE_NAME } from "#/core/infra/names";

function cookiePart(setCookie: string): string {
  return setCookie.split(";")[0];
}

describe("the Google sign in state cookie", () => {
  it("keeps the state for the callback to compare", async () => {
    const setCookie = await saveGoogleOauthState("the-state.sig", true);

    expect(await loadGoogleOauthState(cookiePart(setCookie))).toBe(
      "the-state.sig",
    );
  });

  it("is host only, http only, short lived, and secure when asked", async () => {
    const secure = await saveGoogleOauthState("s", true);
    const plain = await saveGoogleOauthState("s", false);

    expect(secure.startsWith(`${GOOGLE_OAUTH_STATE_COOKIE_NAME}=`)).toBe(true);
    expect(secure).toContain("HttpOnly");
    expect(secure).toContain("SameSite=Lax");
    expect(secure).toContain("Max-Age=600");
    expect(secure).toContain("Secure");
    expect(secure).not.toContain("Domain");
    expect(plain).not.toContain("Secure");
  });

  it("is gone once cleared, and nothing without a cookie", async () => {
    expect(await clearGoogleOauthState(true)).toContain("Max-Age=0");
    expect(await loadGoogleOauthState(null)).toBeNull();
  });
});
