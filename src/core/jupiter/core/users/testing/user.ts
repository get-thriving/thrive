// A user for a test, as the WebAPI sends it (ADR 0027).
import type {
  EmailAddress,
  EntityId,
  Timestamp,
  Timezone,
  User,
  UserName,
} from "@jupiter/webapi-client";
import {
  UserAuthMethod,
  UserCategory,
  UserFeature,
  UserRole,
} from "@jupiter/webapi-client";

/** Ada, a standard, verified user with every feature open. */
export function aUser(overrides: Partial<User> = {}): User {
  return {
    ref_id: "1" as EntityId,
    version: 1,
    archived: false,
    created_time: "2026-01-01T09:00:00Z" as Timestamp,
    last_modified_time: "2026-01-01T09:00:00Z" as Timestamp,
    category: UserCategory.STANDARD,
    role: UserRole.STANDARD,
    email_address: "ada@example.com" as EmailAddress,
    name: "Ada Lovelace" as UserName,
    avatar_image_ref_id: null,
    timezone: "UTC" as Timezone,
    feature_flags: Object.fromEntries(
      Object.values(UserFeature).map((feature) => [feature, true]),
    ),
    auth_sign_up_method: UserAuthMethod.LOCAL,
    verified: true,
    ...overrides,
  };
}
