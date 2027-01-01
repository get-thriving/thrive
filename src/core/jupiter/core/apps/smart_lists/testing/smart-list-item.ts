// A smart list item for a test, as the WebAPI sends it (ADR 0027).
import type {
  EntityId,
  SmartListItem,
  SmartListItemName,
  Timestamp,
  URL,
} from "@jupiter/webapi-client";

/** A book to read, not read yet, with a link to it. */
export function aSmartListItem(
  refId: string,
  overrides: Partial<SmartListItem> = {},
): SmartListItem {
  return {
    ref_id: refId as EntityId,
    version: 1,
    archived: false,
    created_time: "2026-06-01T09:00:00Z" as Timestamp,
    last_modified_time: "2026-06-01T09:00:00Z" as Timestamp,
    name: "Read Middlemarch" as SmartListItemName,
    smart_list_ref_id: "1",
    is_done: false,
    completed_time: null,
    url: "https://books.example/middlemarch" as URL,
    ...overrides,
  };
}
