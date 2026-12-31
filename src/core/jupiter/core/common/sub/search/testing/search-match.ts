// What a search finds, for a test, as the WebAPI sends it (ADR 0027): the
// habit "Walk", modified on the 10th of June 2026.
import {
  type ADate,
  type EntityId,
  type EntityName,
  NamedEntityTag,
  type SearchMatch,
  type SearchResult,
  type Timestamp,
} from "@jupiter/webapi-client";

export function aSearchMatch(
  overrides: Partial<SearchMatch["summary"]> = {},
  snippets: Partial<Pick<SearchMatch, "name_snippet" | "note_snippet">> = {},
): SearchMatch {
  return {
    summary: {
      entity_tag: NamedEntityTag.HABIT,
      parent_ref_id: "4" as EntityId,
      ref_id: "3" as EntityId,
      name: "Walk" as EntityName,
      archived: false,
      created_time: "2026-06-01T09:00:00Z" as Timestamp,
      last_modified_time: "2026-06-10T09:00:00Z" as Timestamp,
      ...overrides,
    },
    search_rank: 1,
    name_snippet: snippets.name_snippet ?? "",
    note_snippet: snippets.note_snippet ?? "",
  };
}

export function aSearchResult(
  matches: SearchMatch[],
  totalMatchCount = matches.length,
): SearchResult {
  return {
    search_time: "2026-06-15" as ADate,
    matches,
    total_match_count: totalMatchCount,
  };
}
