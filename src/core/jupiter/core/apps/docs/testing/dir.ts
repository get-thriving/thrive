// Folders and docs for a test, as the WebAPI sends them (ADR 0027).
import type {
  Dir,
  DirLoadResult,
  DirLoadResultEntry,
  DirLoadSubdirEntry,
  DirName,
  Doc,
  DocIdempotencyKey,
  DocName,
  EntityId,
  Tag,
  Timestamp,
  UserLight,
} from "@jupiter/webapi-client";

import { aNote } from "#/core/common/sub/notes/testing/note";

const ADA = { ref_id: "1", name: "Ada" } as UserLight;

/** A folder: the collection's root when it has no parent. */
export function aDir(
  refId: string,
  name: string,
  parentDirRefId: string | null,
  overrides: Partial<Dir> = {},
): Dir {
  return {
    ref_id: refId as EntityId,
    version: 1,
    archived: false,
    created_time: "2026-06-01T09:00:00Z" as Timestamp,
    last_modified_time: "2026-06-01T09:00:00Z" as Timestamp,
    name: name as DirName,
    doc_collection_ref_id: "1",
    parent_dir_ref_id: parentDirRefId as EntityId | null,
    ...overrides,
  };
}

/** A doc in a folder, with its note, created and modified when told. */
export function aDocEntry(
  refId: string,
  name: string,
  times: { created: string; modified: string },
  tags: Tag[] = [],
  text = "Walk at dawn",
): DirLoadResultEntry {
  const doc: Doc = {
    ref_id: refId as EntityId,
    version: 1,
    archived: false,
    created_time: times.created as Timestamp,
    last_modified_time: times.modified as Timestamp,
    name: name as DocName,
    doc_collection_ref_id: "1",
    parent_dir_ref_id: "2" as EntityId,
    idempotency_key: `key-${refId}` as DocIdempotencyKey,
  };
  const note = aNote({
    content: text ? aNote().content.map((block) => ({ ...block, text })) : [],
  });
  return { doc, tags, note, owner: ADA };
}

/** A subfolder of a folder. */
export function aSubdirEntry(dir: Dir, tags: Tag[] = []): DirLoadSubdirEntry {
  return { dir, tags, owner: ADA };
}

/** What loading a folder gives: the folder, its subfolders and its docs. */
export function aDirLoad(
  dir: Dir,
  subdirs: DirLoadSubdirEntry[],
  entries: DirLoadResultEntry[],
): DirLoadResult {
  return { dir, subdirs, entries, owner: ADA };
}
