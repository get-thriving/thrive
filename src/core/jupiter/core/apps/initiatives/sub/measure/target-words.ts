/** A target, and how it is going, in words. */
import type {
  ADate,
  InitiativeCheckpoint,
  InitiativeMeasureEntry,
} from "@jupiter/webapi-client";
import {
  InitiativeBigPlanTarget,
  InitiativeCheckpointState,
  InitiativeMetricTarget,
  InitiativeShareTarget,
  InitiativeTargetSide,
  InitiativeTimesTarget,
} from "@jupiter/webapi-client";

import { periodName } from "#/core/common/recurring-task-period";
import {
  dayName,
  dayNameInYear,
} from "#/core/apps/initiatives/initiative-date";
import type { RecurringFacts } from "#/core/apps/initiatives/sub/measure/subject-facts";
import {
  isRecurringFacts,
  measureEntryFacts,
} from "#/core/apps/initiatives/sub/measure/subject-facts";
import { isPercentTarget } from "#/core/apps/initiatives/sub/measure/target-draft";
import type { InitiativeTargetKind } from "#/core/apps/initiatives/sub/measure/target-draft";

/** A number with no more digits than say something. */
export function numberName(value: number): string {
  return String(Math.round(value * 100) / 100);
}

/** A value of a target in its unit: `90%` or `85`. */
export function targetValueName(
  kind: InitiativeTargetKind,
  value: number,
): string {
  return isPercentTarget(kind) ? `${numberName(value)}%` : numberName(value);
}

/** How often a habit or chore comes up: `Daily`, `3x weekly`. */
export function cadenceName(facts: RecurringFacts): string {
  return facts.repeats > 1
    ? `${facts.repeats}x ${periodName(facts.period).toLowerCase()}`
    : periodName(facts.period);
}

/** What is wanted of an outcome or an effort: `At most, next 87 by 1 Jun 2027`. */
export function targetWords(
  entry: InitiativeMeasureEntry,
  initiativeEnd: ADate,
): string {
  const { target } = entry.measure;
  if (target.kind === InitiativeBigPlanTarget.kind.BIG_PLAN) {
    return `Done by ${dayName(target.date ?? initiativeEnd)}`;
  }

  const index = shownCheckpoint(entry, target.checkpoints);
  const { value, date } = target.checkpoints[index];
  const isOneOfMany = target.checkpoints.length > 1;
  const isLast = index === target.checkpoints.length - 1;
  const unit =
    target.kind === InitiativeTimesTarget.kind.TIMES
      ? value === 1
        ? " time"
        : " times"
      : "";
  const goal = `${targetValueName(target.kind, value)}${unit} by ${dayName(date ?? initiativeEnd)}`;
  const nextGoal = isOneOfMany && !isLast ? `next ${goal}` : goal;
  const facts = measureEntryFacts(entry);
  switch (target.kind) {
    case InitiativeMetricTarget.kind.METRIC: {
      const side =
        target.side === InitiativeTargetSide.AT_MOST ? "At most" : "At least";
      const held = target.hold_for_months
        ? `, held ${target.hold_for_months} ${target.hold_for_months === 1 ? "month" : "months"}`
        : "";
      return isOneOfMany && !isLast
        ? `${side}, ${nextGoal}${held}`
        : `${side} ${goal}${held}`;
    }
    case InitiativeShareTarget.kind.SHARE:
    case InitiativeTimesTarget.kind.TIMES:
      return facts && isRecurringFacts(facts)
        ? `${cadenceName(facts)}, ${nextGoal}`
        : capitalized(nextGoal);
    default:
      return capitalized(nextGoal);
  }
}

/** The checkpoint that matters now: the next one, or else the last. */
function shownCheckpoint(
  entry: InitiativeMeasureEntry,
  checkpoints: InitiativeCheckpoint[],
): number {
  const next = (entry.progress?.checkpoints ?? []).findIndex(
    ({ state }) => state === InitiativeCheckpointState.NEXT,
  );
  return next === -1 ? checkpoints.length - 1 : next;
}

function capitalized(text: string): string {
  return text.charAt(0).toUpperCase() + text.slice(1);
}

/** Where an outcome or an effort is now: `86.2, from 93`, `8 of 8 since 2 Jun`. */
export function currentWords(entry: InitiativeMeasureEntry): string {
  const { progress } = entry;
  const { target } = entry.measure;
  if (!progress) {
    return "";
  }
  const { current, done_cnt: done, total_cnt: total } = progress;
  const isKnown = current !== null && current !== undefined;
  switch (target.kind) {
    case InitiativeMetricTarget.kind.METRIC:
      if (!isKnown) {
        return "No entries yet";
      }
      if (progress.holding_since) {
        return `${numberName(current)} since ${dayNameInYear(progress.holding_since)}`;
      }
      return progress.start_value !== null &&
        progress.start_value !== undefined &&
        progress.start_value !== current
        ? `${numberName(current)}, from ${numberName(progress.start_value)}`
        : numberName(current);
    case InitiativeTimesTarget.kind.TIMES:
      return `${numberName(current ?? 0)} of ${numberName(
        target.checkpoints[target.checkpoints.length - 1].value,
      )}`;
    case InitiativeShareTarget.kind.SHARE:
      if (!isKnown) {
        return "Nothing due yet";
      }
      return `${done} of ${total}, ${numberName(current)}%${
        target.checkpoints.length > 1 && progress.since
          ? ` since ${dayNameInYear(progress.since)}`
          : ""
      }`;
    case InitiativeBigPlanTarget.kind.BIG_PLAN:
      return total ? `${done} of ${total} tasks` : "No tasks";
    default:
      return total ? `${done} of ${total} items` : "No items yet";
  }
}
