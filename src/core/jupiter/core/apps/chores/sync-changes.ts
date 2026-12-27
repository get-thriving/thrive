/**
 * What a sync of a chore would carry to its inbox tasks (ADR 0029): each of
 * the fields its tasks copy that differs between what they were last made
 * from, `chore.synced`, and the chore as it is now.
 */
import type { Chore, ChoreUpdateArgs } from "@jupiter/webapi-client";

import { noSchedulingParamsUpdateArgs } from "#/core/common/scheduling-params-form";
import type { SyncChange } from "#/core/common/sync-change";
import { SyncChanges } from "#/core/common/sync-change";

/** The changes a sync would make, in the order the editor shows the rows. */
export function choreSyncChanges(chore: Chore): SyncChange[] {
  return new SyncChanges().addRecurringTask(chore.synced, chore).all;
}

/**
 * The update that puts a chore back as its tasks have it: what they were
 * last made from, which leaves it in sync again with nothing to make.
 */
export function chorePutBackUpdateArgs(chore: Chore): ChoreUpdateArgs {
  const synced = chore.synced;
  const was = synced.gen_params;
  const to = <T>(value: T) => ({ should_change: true, value });
  return {
    ref_id: chore.ref_id,
    name: to(synced.name),
    aspect_ref_id: { should_change: false },
    chapter_ref_id: { should_change: false },
    goal_ref_id: { should_change: false },
    stack_ref_id: { should_change: false },
    is_key: to(synced.is_key),
    eisen: to(was.eisen),
    difficulty: to(was.difficulty),
    actionable_from_day: to(was.actionable_from_day ?? null),
    actionable_from_month: to(was.actionable_from_month ?? null),
    due_at_day: to(was.due_at_day ?? null),
    due_at_month: to(was.due_at_month ?? null),
    must_do: { should_change: false },
    skip_rule: to(was.skip_rule ?? null),
    start_at_date: { should_change: false },
    end_at_date: { should_change: false },
    suspended: { should_change: false },
    ...noSchedulingParamsUpdateArgs(),
  };
}
