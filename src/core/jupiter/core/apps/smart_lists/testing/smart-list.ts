// A smart list for a test, as the WebAPI sends it (ADR 0027).
import type {
  EntityId,
  SmartList,
  SmartListName,
  Timestamp,
} from "@jupiter/webapi-client";

/** "Books", a smart list with no icon. */
export function aSmartList(
  refId: string,
  overrides: Partial<SmartList> = {},
): SmartList {
  return {
    ref_id: refId as EntityId,
    version: 1,
    archived: false,
    created_time: "2026-06-01T09:00:00Z" as Timestamp,
    last_modified_time: "2026-06-01T09:00:00Z" as Timestamp,
    name: "Books" as SmartListName,
    smart_list_collection_ref_id: "1",
    icon: null,
    ...overrides,
  };
}
