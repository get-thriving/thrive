import { UserRole } from "@jupiter/webapi-client";
import { describe, expect, it } from "vitest";

import { userRoleName } from "#/core/users/user-role";

describe("userRoleName", () => {
  it("names each role", () => {
    expect(userRoleName(UserRole.ADMIN)).toBe("Admin");
    expect(userRoleName(UserRole.STANDARD)).toBe("Standard");
  });
});
