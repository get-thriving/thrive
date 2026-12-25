/**
 * What a sync of a habit would carry to its inbox tasks (ADR 0029): each of
 * the fields its tasks copy that differs between what they were last made
 * from, `habit.synced`, and the habit as it is now.
 */
import type {
  Habit,
  HabitSyncedState,
  HabitUpdateArgs,
  RecurringTaskGenParams,
} from "@jupiter/webapi-client";

import { strategyName } from "#/core/apps/habits/repeats-strategy";
import { difficultyName } from "#/core/common/difficulty";
import { eisenName } from "#/core/common/eisen";
import { noSchedulingParamsUpdateArgs } from "#/core/common/scheduling-params-form";

export interface HabitSyncChange {
  /** What changed, as a person would call it. */
  what: string;
  /** What the tasks have, and what a sync gives them. */
  from: string;
  to: string;
}

const NOT_SET = "not set";

function shown(value: string | number | null | undefined): string {
  return value === null || value === undefined || value === ""
    ? NOT_SET
    : String(value);
}

function windowPart(
  day: number | null | undefined,
  month: number | null | undefined,
): string {
  if ((day ?? null) === null && (month ?? null) === null) {
    return NOT_SET;
  }
  const parts = [];
  if ((month ?? null) !== null) {
    parts.push(`month ${month}`);
  }
  if ((day ?? null) !== null) {
    parts.push(`day ${day}`);
  }
  return parts.join(", ");
}

function repeats(
  state: Pick<HabitSyncedState, "repeats_strategy" | "repeats_in_period_count">,
): string {
  if (!state.repeats_strategy) {
    return "once";
  }
  return `${state.repeats_in_period_count ?? NOT_SET} times, ${strategyName(state.repeats_strategy).toLowerCase()}`;
}

/** The changes a sync would make, in the order the editor shows the rows. */
export function habitSyncChanges(habit: Habit): HabitSyncChange[] {
  const before = habit.synced;
  const was: RecurringTaskGenParams = before.gen_params;
  const now: RecurringTaskGenParams = habit.gen_params;
  const changes: HabitSyncChange[] = [];
  const add = (what: string, from: string, to: string) => {
    if (from !== to) {
      changes.push({ what, from, to });
    }
  };

  add("Name", before.name, habit.name);
  add("Key", before.is_key ? "yes" : "no", habit.is_key ? "yes" : "no");
  add("Eisenhower", eisenName(was.eisen), eisenName(now.eisen));
  add(
    "Difficulty",
    difficultyName(was.difficulty),
    difficultyName(now.difficulty),
  );
  add(
    "Actionable from",
    windowPart(was.actionable_from_day, was.actionable_from_month),
    windowPart(now.actionable_from_day, now.actionable_from_month),
  );
  add(
    "Due at",
    windowPart(was.due_at_day, was.due_at_month),
    windowPart(now.due_at_day, now.due_at_month),
  );
  add("Skip rule", shown(was.skip_rule), shown(now.skip_rule));
  add("Repeats", repeats(before), repeats(habit));
  return changes;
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
