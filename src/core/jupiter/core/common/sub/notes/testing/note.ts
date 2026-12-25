// A note for a test, as the WebAPI sends it (ADR 0027): one paragraph, on a
// habit.
import type {
  CorrelationId,
  EntityId,
  EntityLink,
  EntityName,
  Note,
  Timestamp,
} from "@jupiter/webapi-client";
import { NamedEntityTag, ParagraphBlock } from "@jupiter/webapi-client";

import { noteStdOwner } from "#/core/common/sub/notes/note-std-owner";

export function aNote(overrides: Partial<Note> = {}): Note {
  return {
    ref_id: "7" as EntityId,
    version: 1,
    archived: false,
    created_time: "2026-01-01T09:00:00Z" as Timestamp,
    last_modified_time: "2026-01-01T09:00:00Z" as Timestamp,
    name: "Note" as EntityName,
    note_collection_ref_id: "1",
    owner: noteStdOwner(NamedEntityTag.HABIT, "3") as EntityLink,
    content: [
      {
        correlation_id: "c1" as CorrelationId,
        kind: ParagraphBlock.kind.PARAGRAPH,
        text: "Walk at dawn",
      },
    ],
    ...overrides,
  };
}
