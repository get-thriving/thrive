// What the WebAPI says of the current user's access to an entity, for a test
// (ADR 0027).
import {
  AccessLevel,
  type AccessStatus,
  AccessStatusReason,
  type EntityId,
  type EntityLink,
  type Timestamp,
} from "@jupiter/webapi-client";

/** The current user (1) has the entity, as its owner unless a test says. */
export function anAccessStatus(
  entity: string,
  accessLevel: AccessLevel = AccessLevel.OWNER,
): AccessStatus {
  return {
    created_time: "2026-06-01T09:00:00Z" as Timestamp,
    last_modified_time: "2026-06-01T09:00:00Z" as Timestamp,
    access_domain_ref_id: "1",
    entity: entity as EntityLink,
    user_ref_id: "1" as EntityId,
    access_level: accessLevel,
    reason: AccessStatusReason.GRANT,
    access_grant_ref_id: "1" as EntityId,
  };
}
