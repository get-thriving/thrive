// @vitest-environment node
import { describe, expect, it } from "vitest";

import {
  SHOW_RECOVERY_TOKEN_PATH,
  loadRecoveryToken,
  saveRecoveryToken,
} from "#/core/auth/recovery-token.server";
import { RECOVERY_TOKEN_COOKIE_NAME } from "#/core/infra/names";

function cookiePart(setCookie: string): string {
  return setCookie.split(";")[0];
}

describe("the recovery token cookie", () => {
  it("hands the token to the page that shows it", async () => {
    const setCookie = await saveRecoveryToken("rt-123", true);

    expect(await loadRecoveryToken(cookiePart(setCookie))).toBe("rt-123");
  });

  it("goes only to that page, out of reach of scripts, for a short while", async () => {
    const secure = await saveRecoveryToken("rt", true);
    const plain = await saveRecoveryToken("rt", false);

    expect(secure.startsWith(`${RECOVERY_TOKEN_COOKIE_NAME}=`)).toBe(true);
    expect(secure).toContain(`Path=${SHOW_RECOVERY_TOKEN_PATH}`);
    expect(secure).toContain("HttpOnly");
    expect(secure).toContain("SameSite=Strict");
    expect(secure).toContain("Max-Age=900");
    expect(secure).toContain("Secure");
    expect(secure).not.toContain("Domain");
    expect(plain).not.toContain("Secure");
  });

  it("is nothing without a cookie, or with an empty one", async () => {
    expect(await loadRecoveryToken(null)).toBeNull();
    expect(
      await loadRecoveryToken(cookiePart(await saveRecoveryToken("", true))),
    ).toBeNull();
  });
});
