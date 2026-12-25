// Invites and access requests for a test, as the WebAPI sends them (ADR 0027):
// Bob shares the habit "Walk" with the current user, as a writer.
import {
  AccessLevel,
  type CollaborationEntry,
  type CollaborationInviteEntry,
  type CollaborationRequestEntry,
  NamedEntityTag,
} from "@jupiter/webapi-client";

const BOB = { ref_id: "2", name: "Bob", email_address: "bob@example.com" };
const WALK = { ref_id: "3", name: "Walk", entity_tag: NamedEntityTag.HABIT };

export function anInvite(refId = "40"): CollaborationInviteEntry {
  return {
    entity: WALK,
    access_invite: {
      ref_id: refId,
      last_modified_time: "2026-06-12T00:00:00Z",
    },
    access_grant: { access_level: AccessLevel.WRITER },
    subject: BOB,
  } as unknown as CollaborationInviteEntry;
}

export function aRequest(refId = "50"): CollaborationRequestEntry {
  return {
    entity: WALK,
    access_request: {
      ref_id: refId,
      access_level: AccessLevel.READER,
      last_modified_time: "2026-06-12T00:00:00Z",
    },
    subject: BOB,
  } as unknown as CollaborationRequestEntry;
}

export function aGrant(refId = "60"): CollaborationEntry {
  return {
    entity: WALK,
    access_grant: {
      ref_id: refId,
      access_level: AccessLevel.WRITER,
      last_modified_time: "2026-06-12T00:00:00Z",
    },
    subject: BOB,
  } as unknown as CollaborationEntry;
}
