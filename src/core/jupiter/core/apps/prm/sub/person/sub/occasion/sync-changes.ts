/**
 * What a sync of an occasion would carry to its tasks and calendar blocks
 * (ADR 0029): each of the fields they copy that differs between what they
 * were last made from, `occasion.synced`, and the occasion as it is now.
 */
import type { Occasion, OccasionUpdateArgs } from "@jupiter/webapi-client";

import { occasionNoUpdateArgs } from "#/core/apps/prm/sub/person/sub/occasion/inline-rows";
import { occasionKindName } from "#/core/apps/prm/sub/person/sub/occasion/kind";
import type { SyncChange } from "#/core/common/sync-change";
import { SyncChanges } from "#/core/common/sync-change";

/** The changes a sync would make, in the order the editor shows the rows. */
export function occasionSyncChanges(occasion: Occasion): SyncChange[] {
  const synced = occasion.synced;
  return new SyncChanges()
    .add("Name", synced.name, occasion.name)
    .add("Kind", occasionKindName(synced.kind), occasionKindName(occasion.kind))
    .add("Date", synced.date, occasion.date).all;
}

/**
 * The update that puts an occasion back as its tasks have it: what they were
 * last made from, which leaves it in sync again with nothing to make.
 */
export function occasionPutBackUpdateArgs(
  occasion: Occasion,
): OccasionUpdateArgs {
  const synced = occasion.synced;
  return {
    ...occasionNoUpdateArgs(occasion.ref_id),
    name: { should_change: true, value: synced.name },
    kind: { should_change: true, value: synced.kind },
    date: { should_change: true, value: synced.date },
  };
}
