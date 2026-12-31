import { Hosting, UserRole } from "@jupiter/webapi-client";
import type {
  AdminUserSummary,
  User,
  UserFeature,
} from "@jupiter/webapi-client";

import type { GlobalPropertiesClient } from "#/core/config-client";

export function isUserFeatureAvailable(
  user: User,
  feature: UserFeature,
): boolean {
  return user.feature_flags[feature];
}

/**
 * Whether the admin pages are for this user: an admin, on a deployment that is
 * not the hosted one, where roles grant nothing.
 */
export function isUserAdminAvailable(
  user: User,
  globalProperties: Pick<GlobalPropertiesClient, "hosting">,
): boolean {
  return (
    user.role === UserRole.ADMIN &&
    globalProperties.hosting !== Hosting.HOSTED_GLOBAL
  );
}

/**
 * Whether an admin can remove this user from the admin pages. Not themselves,
 * who close their account from the account page, and not an admin.
 */
export function canRemoveUser(
  summary: AdminUserSummary,
  currentUser: User,
): boolean {
  return (
    summary.ref_id !== currentUser.ref_id && summary.role !== UserRole.ADMIN
  );
}

/** Whether an admin can make this user an admin: they are not one already. */
export function canPromoteUser(summary: AdminUserSummary): boolean {
  return summary.role === UserRole.STANDARD;
}
