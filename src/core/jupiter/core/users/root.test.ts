import type { AdminUserSummary, EntityId } from "@jupiter/webapi-client";
import { Hosting, UserFeature, UserRole } from "@jupiter/webapi-client";
import { describe, expect, it } from "vitest";

import {
  canPromoteUser,
  canRemoveUser,
  isUserAdminAvailable,
  isUserFeatureAvailable,
} from "#/core/users/root";
import { aUser } from "#/core/users/testing/user";

const ADA = aUser({ ref_id: "1" as EntityId, role: UserRole.ADMIN });

function summary(refId: string, role: UserRole): AdminUserSummary {
  return { ref_id: refId, role } as AdminUserSummary;
}

describe("users", () => {
  it("says whether a feature is open to the user", () => {
    const bob = aUser({ feature_flags: { [UserFeature.GAMIFICATION]: false } });

    expect(isUserFeatureAvailable(ADA, UserFeature.GAMIFICATION)).toBe(true);
    expect(isUserFeatureAvailable(bob, UserFeature.GAMIFICATION)).toBe(false);
  });

  it("opens the admin pages to an admin, but not on the hosted deployment", () => {
    expect(isUserAdminAvailable(ADA, { hosting: Hosting.SELF_HOSTED })).toBe(
      true,
    );
    expect(isUserAdminAvailable(ADA, { hosting: Hosting.LOCAL })).toBe(true);
    expect(isUserAdminAvailable(ADA, { hosting: Hosting.HOSTED_GLOBAL })).toBe(
      false,
    );
    expect(
      isUserAdminAvailable(aUser({ role: UserRole.STANDARD }), {
        hosting: Hosting.SELF_HOSTED,
      }),
    ).toBe(false);
  });

  it("lets an admin remove others who are not admins", () => {
    expect(canRemoveUser(summary("2", UserRole.STANDARD), ADA)).toBe(true);
    expect(canRemoveUser(summary("2", UserRole.ADMIN), ADA)).toBe(false);
    expect(canRemoveUser(summary("1", UserRole.STANDARD), ADA)).toBe(false);
  });

  it("promotes only those who are not admins yet", () => {
    expect(canPromoteUser(summary("2", UserRole.STANDARD))).toBe(true);
    expect(canPromoteUser(summary("2", UserRole.ADMIN))).toBe(false);
  });
});
