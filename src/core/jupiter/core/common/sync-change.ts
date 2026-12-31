/**
 * What a sync of an entity that makes inbox tasks would carry to them (ADR
 * 0029): each field its tasks copy that differs between what they were last
 * made from and the entity as it is now.
 */
import type { RecurringTaskGenParams } from "@jupiter/webapi-client";

import { difficultyName } from "#/core/common/difficulty";
import { eisenName } from "#/core/common/eisen";

export interface SyncChange {
  /** What changed, as a person would call it. */
  what: string;
  /** What the tasks have, and what a sync gives them. */
  from: string;
  to: string;
}

/** What every task generator copies onto its tasks. */
export interface RecurringTaskSyncValues {
  name: string;
  is_key: boolean;
  gen_params: RecurringTaskGenParams;
}

export const NOT_SET = "not set";

/** A value as the change list says it. */
export function shownValue(value: string | number | null | undefined): string {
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

/** Collects the changes, leaving out what is the same either way. */
export class SyncChanges {
  readonly all: SyncChange[] = [];

  add(what: string, from: string, to: string): this {
    if (from !== to) {
      this.all.push({ what, from, to });
    }
    return this;
  }

  /**
   * The fields every generator's tasks copy: its name, key and gen params,
   * in the order the editors show them.
   */
  addRecurringTask(
    before: RecurringTaskSyncValues,
    now: RecurringTaskSyncValues,
  ): this {
    const was = before.gen_params;
    const is = now.gen_params;
    return this.add("Name", before.name, now.name)
      .add("Key", before.is_key ? "yes" : "no", now.is_key ? "yes" : "no")
      .add("Eisenhower", eisenName(was.eisen), eisenName(is.eisen))
      .add(
        "Difficulty",
        difficultyName(was.difficulty),
        difficultyName(is.difficulty),
      )
      .add(
        "Actionable from",
        windowPart(was.actionable_from_day, was.actionable_from_month),
        windowPart(is.actionable_from_day, is.actionable_from_month),
      )
      .add(
        "Due at",
        windowPart(was.due_at_day, was.due_at_month),
        windowPart(is.due_at_day, is.due_at_month),
      )
      .add("Skip rule", shownValue(was.skip_rule), shownValue(is.skip_rule));
  }
}
