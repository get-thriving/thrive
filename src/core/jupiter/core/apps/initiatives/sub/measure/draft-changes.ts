/** The changes the editor of a target makes to a draft. */
import type { ADate } from "@jupiter/webapi-client";
import {
  InitiativeMetricTarget,
  InitiativeShareTarget,
  InitiativeTimesTarget,
  NamedEntityTag,
} from "@jupiter/webapi-client";
import type { DateTime } from "luxon";

import { aDateToDate, dateToAdate } from "#/core/common/adate";
import type {
  InitiativeSubjectFacts,
  RecurringFacts,
} from "#/core/apps/initiatives/sub/measure/subject-facts";
import type {
  CheckpointDraft,
  InitiativeRange,
  InitiativeTargetDraft,
} from "#/core/apps/initiatives/sub/measure/target-draft";
import { timesDue } from "#/core/apps/initiatives/sub/measure/target-hints";

const USUAL_PERCENT = 90;

/** Change one of the checkpoints. */
export function withCheckpoint(
  draft: InitiativeTargetDraft,
  index: number,
  change: Partial<CheckpointDraft>,
): InitiativeTargetDraft {
  return {
    ...draft,
    checkpoints: draft.checkpoints.map((checkpoint, at) =>
      at === index ? { ...checkpoint, ...change } : checkpoint,
    ),
  };
}

export function withoutCheckpoint(
  draft: InitiativeTargetDraft,
  index: number,
): InitiativeTargetDraft {
  return {
    ...draft,
    checkpoints: draft.checkpoints.filter((_, at) => at !== index),
  };
}

/**
 * Add a checkpoint, or null when there is no day left for one. It goes at the end of
 * the initiative, or when the last is there already, half way to that.
 */
export function withAnotherCheckpoint(
  draft: InitiativeTargetDraft,
  facts: InitiativeSubjectFacts,
  range: InitiativeRange,
  today: ADate,
): InitiativeTargetDraft | null {
  const { checkpoints } = draft;
  const last = checkpoints[checkpoints.length - 1];
  const before: CheckpointDraft | undefined =
    checkpoints[checkpoints.length - 2];
  if (checkpoints.some(({ date }) => !date)) {
    return null;
  }
  if (last.date < range.end) {
    return {
      ...draft,
      checkpoints: [...checkpoints, { value: last.value, date: range.end }],
    };
  }
  const from = before?.date ?? (today > range.start ? today : range.start);
  const date = halfWay(from, last.date);
  if (date === null) {
    return null;
  }
  const fromValue =
    before?.value ??
    (facts.tag === NamedEntityTag.METRIC
      ? String(facts.startValue ?? last.value)
      : "0");
  return {
    ...draft,
    checkpoints: [
      ...checkpoints.slice(0, -1),
      { value: middleValue(draft, fromValue, last.value), date },
      last,
    ],
  };
}

function halfWay(from: ADate, to: ADate): ADate | null {
  const start = aDateToDate(from);
  const end = aDateToDate(to);
  const middle = start.plus({
    days: Math.round(end.diff(start, "days").days / 2),
  });
  // The end of a month reads better, when there is one in between.
  const daysFromMiddle = (day: DateTime) =>
    Math.abs(day.diff(middle, "days").days);
  const monthEnd = [middle.minus({ months: 1 }), middle]
    .map((day) => day.endOf("month").startOf("day"))
    .filter((day) => day > start && day < end)
    .sort((a, b) => daysFromMiddle(a) - daysFromMiddle(b))[0];
  const day = monthEnd ?? middle;
  return day > start && day < end ? dateToAdate(day as DateTime<true>) : null;
}

function middleValue(
  draft: InitiativeTargetDraft,
  from: string,
  to: string,
): string {
  const middle = (Number(from) + Number(to)) / 2;
  if (to.trim() === "" || !Number.isFinite(middle)) {
    return to;
  }
  return draft.kind === InitiativeMetricTarget.kind.METRIC
    ? String(Math.round(middle * 10) / 10)
    : String(Math.max(1, Math.round(middle)));
}

/**
 * Count the times a habit or chore is done instead of the share of them, or the other
 * way around. A share becomes the number of times it stands for.
 */
export function withRecurringKind(
  draft: InitiativeTargetDraft,
  kind: InitiativeShareTarget.kind.SHARE | InitiativeTimesTarget.kind.TIMES,
  facts: RecurringFacts,
  range: InitiativeRange,
): InitiativeTargetDraft {
  return {
    ...draft,
    kind,
    checkpoints: draft.checkpoints.map(({ value, date }) => {
      if (kind === InitiativeShareTarget.kind.SHARE || !date) {
        return { value: String(USUAL_PERCENT), date };
      }
      const due = timesDue(facts, range.start, date);
      const times = Math.round((due * (Number(value) || USUAL_PERCENT)) / 100);
      return { value: String(Math.max(1, times)), date };
    }),
  };
}
