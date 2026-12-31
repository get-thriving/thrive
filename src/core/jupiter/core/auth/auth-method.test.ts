import { UserAuthMethod } from "@jupiter/webapi-client";
import { describe, expect, it } from "vitest";

import { authMethodName } from "#/core/auth/auth-method";

describe("authMethodName", () => {
  it("names each way of signing in", () => {
    expect(authMethodName(UserAuthMethod.LOCAL)).toBe("Email and password");
    expect(authMethodName(UserAuthMethod.GOOGLE)).toBe("Google");
    expect(authMethodName(UserAuthMethod.APPLE)).toBe("Apple");
  });
});
