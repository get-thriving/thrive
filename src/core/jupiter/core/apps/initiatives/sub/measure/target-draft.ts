/**
 * A target while it is being set. Numbers are the text typed for them, and every
 * date is there: the last day of the initiative stands for "at the end of it".
 */
import type { ADate } from "@jupiter/webapi-client";
import {
  InitiativeBigPlanTarget,
  InitiativeMetricTarget,
  InitiativeShareTarget,
  InitiativeSmartListTarget,
  InitiativeTargetSide,
  InitiativeTimesTarget,
  MetricDirection,
  NamedEntityTag,
} from "@jupiter/webapi-client";

import { aDateToDate, dateToAdate } from "#/core/common/adate";
import { dayName } from "#/core/apps/initiatives/initiative-date";
import type { InitiativeSubjectFacts } from "#/core/apps/initiatives/sub/measure/subject-facts";
import type { InitiativeTarget } from "#/core/apps/initiatives/sub/measure/target";

export interface CheckpointDraft {
  value: string;
  date: ADate;
}

export type InitiativeTargetKind = InitiativeTarget["kind"];

export interface InitiativeTargetDraft {
  kind: InitiativeTargetKind;
  /** For a metric. */
  side: InitiativeTargetSide;
  /** For a metric: months, or nothing when it is not to be held. */
  holdForMonths: string;
  /** A big plan has the one, and only its date matters. */
  checkpoints: CheckpointDraft[];
}

/** When an initiative is, which is what the dates of its targets are checked against. */
export interface InitiativeRange {
  start: ADate;
  end: ADate;
}

/** The target to start from for something: one checkpoint, at the end. */
export function newTargetDraft(
  facts: InitiativeSubjectFacts,
  range: InitiativeRange,
): InitiativeTargetDraft {
  const draft: InitiativeTargetDraft = {
    kind: InitiativeBigPlanTarget.kind.BIG_PLAN,
    side: InitiativeTargetSide.AT_LEAST,
    holdForMonths: "",
    checkpoints: [{ value: "", date: range.end }],
  };
  switch (facts.tag) {
    case NamedEntityTag.BIG_PLAN:
      return draft;
    case NamedEntityTag.METRIC:
      return {
        ...draft,
        kind: InitiativeMetricTarget.kind.METRIC,
        side:
          facts.direction === MetricDirection.DOWN_IS_GOOD
            ? InitiativeTargetSide.AT_MOST
            : InitiativeTargetSide.AT_LEAST,
      };
    case NamedEntityTag.SMART_LIST:
      return {
        ...draft,
        kind: InitiativeSmartListTarget.kind.SMART_LIST,
        checkpoints: [{ value: "100", date: range.end }],
      };
    case NamedEntityTag.HABIT:
    case NamedEntityTag.CHORE:
      return {
        ...draft,
        kind: InitiativeShareTarget.kind.SHARE,
        checkpoints: [{ value: "90", date: range.end }],
      };
  }
}

/** A target as a draft to change. */
export function targetToDraft(
  target: InitiativeTarget,
  range: InitiativeRange,
): InitiativeTargetDraft {
  const draft = {
    kind: target.kind,
    side: InitiativeTargetSide.AT_LEAST,
    holdForMonths: "",
  };
  if (target.kind === InitiativeBigPlanTarget.kind.BIG_PLAN) {
    return {
      ...draft,
      checkpoints: [{ value: "", date: target.date ?? range.end }],
    };
  }
  const checkpoints = target.checkpoints.map(({ value, date }) => ({
    value: String(value),
    date: date ?? range.end,
  }));
  if (target.kind === InitiativeMetricTarget.kind.METRIC) {
    return {
      ...draft,
      side: target.side,
      holdForMonths: target.hold_for_months
        ? String(target.hold_for_months)
        : "",
      checkpoints,
    };
  }
  return { ...draft, checkpoints };
}

/** The target a draft makes. Only for one that has no problem. */
export function draftToTarget(
  draft: InitiativeTargetDraft,
  range: InitiativeRange,
): InitiativeTarget {
  const checkpoints = draft.checkpoints.map(({ value, date }, index) => ({
    value: Number(value),
    // The end of the initiative is left for it to say, so it moves with it.
    date:
      index === draft.checkpoints.length - 1 && date === range.end
        ? null
        : date,
  }));
  switch (draft.kind) {
    case InitiativeMetricTarget.kind.METRIC:
      return {
        kind: draft.kind,
        side: draft.side,
        checkpoints,
        hold_for_months:
          draft.holdForMonths === "" ? null : Number(draft.holdForMonths),
      };
    case InitiativeBigPlanTarget.kind.BIG_PLAN:
      return { kind: draft.kind, date: checkpoints[0].date };
    case InitiativeSmartListTarget.kind.SMART_LIST:
      return { kind: draft.kind, checkpoints };
    case InitiativeShareTarget.kind.SHARE:
      return { kind: draft.kind, checkpoints };
    case InitiativeTimesTarget.kind.TIMES:
      return { kind: draft.kind, checkpoints };
  }
}

/** Whether the values of a kind of target are percents. */
export function isPercentTarget(kind: InitiativeTargetKind): boolean {
  return (
    kind === InitiativeShareTarget.kind.SHARE ||
    kind === InitiativeSmartListTarget.kind.SMART_LIST
  );
}

/** When a value that is reached by its last date has been held, if it is to be. */
export function holdEnds(draft: InitiativeTargetDraft): ADate | null {
  const months = Number(draft.holdForMonths);
  const last = draft.checkpoints[draft.checkpoints.length - 1].date;
  if (draft.holdForMonths === "" || !Number.isInteger(months) || !last) {
    return null;
  }
  return dateToAdate(aDateToDate(last).plus({ months }) as never);
}

/** Why a draft would be refused, before it is sent. The WebAPI has the same rules. */
export function targetDraftProblem(
  draft: InitiativeTargetDraft,
  range: InitiativeRange,
): string | null {
  for (const { value, date } of draft.checkpoints) {
    const problem =
      (draft.kind === InitiativeBigPlanTarget.kind.BIG_PLAN
        ? null
        : valueProblem(draft.kind, value)) ?? dateProblem(date, range);
    if (problem !== null) {
      return problem;
    }
  }
  for (let index = 1; index < draft.checkpoints.length; index++) {
    const before = draft.checkpoints[index - 1];
    const after = draft.checkpoints[index];
    if (after.date <= before.date) {
      return `The one by ${dayName(after.date)} should be after the one by ${dayName(before.date)}`;
    }
    const isForward =
      draft.side === InitiativeTargetSide.AT_MOST
        ? Number(after.value) <= Number(before.value)
        : Number(after.value) >= Number(before.value);
    if (!isForward) {
      return `It should not go back, from ${before.value} to ${after.value}`;
    }
  }
  return draft.kind === InitiativeMetricTarget.kind.METRIC
    ? holdProblem(draft, range)
    : null;
}

function valueProblem(kind: InitiativeTargetKind, text: string): string | null {
  const value = Number(text);
  if (text.trim() === "" || !Number.isFinite(value)) {
    return "A target needs a number";
  }
  if (kind === InitiativeMetricTarget.kind.METRIC) {
    return null;
  }
  if (!Number.isInteger(value) || value < 1) {
    return "It should be a whole number, 1 at the least";
  }
  return isPercentTarget(kind) && value > 100
    ? "It should be 100% at the most"
    : null;
}

function dateProblem(date: ADate, range: InitiativeRange): string | null {
  if (!date) {
    return "A target needs a date";
  }
  return date < range.start || date > range.end
    ? `The dates should be in the initiative, from ${dayName(range.start)} to ${dayName(range.end)}`
    : null;
}

function holdProblem(
  draft: InitiativeTargetDraft,
  range: InitiativeRange,
): string | null {
  if (draft.holdForMonths === "") {
    return null;
  }
  const ends = holdEnds(draft);
  if (ends === null || Number(draft.holdForMonths) < 1) {
    return "It is held for a whole number of months";
  }
  return ends > range.end
    ? `It would be held until ${dayName(ends)}, after the initiative ends`
    : null;
}
