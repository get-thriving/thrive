/**
 * What a sync of a habit would carry to its inbox tasks (ADR 0029): each of
 * the fields its tasks copy that differs between what they were last made
 * from, `habit.synced`, and the habit as it is now.
 */
import type {
  Habit,
  HabitSyncedState,
  HabitUpdateArgs,
} from "@jupiter/webapi-client";

import { strategyName } from "#/core/apps/habits/repeats-strategy";
import { noSchedulingParamsUpdateArgs } from "#/core/common/scheduling-params-form";
import type { SyncChange } from "#/core/common/sync-change";
import { NOT_SET, SyncChanges } from "#/core/common/sync-change";

function repeats(
  state: Pick<HabitSyncedState, "repeats_strategy" | "repeats_in_period_count">,
): string {
  if (!state.repeats_strategy) {
    return "once";
  }
  return `${state.repeats_in_period_count ?? NOT_SET} times, ${strategyName(state.repeats_strategy).toLowerCase()}`;
}

/** The changes a sync would make, in the order the editor shows the rows. */
export function habitSyncChanges(habit: Habit): SyncChange[] {
  return new SyncChanges()
    .addRecurringTask(habit.synced, habit)
    .add("Repeats", repeats(habit.synced), repeats(habit)).all;
}

/**
 * The update that puts a habit back as its tasks have it: what they were
 * last made from, which leaves it in sync again with nothing to make.
 */
export function habitPutBackUpdateArgs(habit: Habit): HabitUpdateArgs {
  const synced = habit.synced;
  const was = synced.gen_params;
  const to = <T>(value: T) => ({ should_change: true, value });
  return {
    ref_id: habit.ref_id,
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
    skip_rule: to(was.skip_rule ?? null),
    repeats_strategy: to(synced.repeats_strategy ?? null),
    repeats_in_period_count: to(synced.repeats_in_period_count ?? null),
    suspended: { should_change: false },
    ...noSchedulingParamsUpdateArgs(),
  };
}
