// A tag for a test, as the WebAPI sends it (ADR 0027).
import type { EntityId, Tag, TagName, Timestamp } from "@jupiter/webapi-client";

/** The tag `name`, in the workspace's one tag domain. */
export function aTag(refId: string, name: string): Tag {
  return {
    ref_id: refId as EntityId,
    version: 1,
    archived: false,
    created_time: "2026-06-01T09:00:00Z" as Timestamp,
    last_modified_time: "2026-06-01T09:00:00Z" as Timestamp,
    name: name as TagName,
    tag_domain_ref_id: "1",
  };
}
