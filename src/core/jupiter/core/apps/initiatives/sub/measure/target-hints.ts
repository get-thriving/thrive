/** What is worth knowing about a target while setting it. */
import type { ADate } from "@jupiter/webapi-client";
import {
  InitiativeShareTarget,
  InitiativeTargetSide,
  NamedEntityTag,
  RecurringTaskPeriod,
} from "@jupiter/webapi-client";

import { aDateToDate } from "#/core/common/adate";
import { dayName } from "#/core/apps/initiatives/initiative-date";
import type {
  InitiativeSubjectFacts,
  RecurringFacts,
} from "#/core/apps/initiatives/sub/measure/subject-facts";
import type {
  InitiativeRange,
  InitiativeTargetDraft,
} from "#/core/apps/initiatives/sub/measure/target-draft";
import {
  cadenceName,
  numberName,
} from "#/core/apps/initiatives/sub/measure/target-words";

export interface TargetHint {
  text: string;
  isWarning: boolean;
}

/** About how many times a habit or chore is due from a day to another. */
export function timesDue(
  facts: Pick<RecurringFacts, "period" | "repeats">,
  from: ADate,
  to: ADate,
): number {
  const start = aDateToDate(from);
  const end = aDateToDate(to).plus({ days: 1 });
  const unit = (
    {
      [RecurringTaskPeriod.DAILY]: "days",
      [RecurringTaskPeriod.WEEKLY]: "weeks",
      [RecurringTaskPeriod.MONTHLY]: "months",
      [RecurringTaskPeriod.QUARTERLY]: "quarters",
      [RecurringTaskPeriod.YEARLY]: "years",
    } as const
  )[facts.period];
  return Math.max(
    0,
    Math.round(end.diff(start, unit).as(unit) * facts.repeats),
  );
}

/** What to say about the target of something, if there is anything to. */
export function targetHint(
  facts: InitiativeSubjectFacts,
  draft: InitiativeTargetDraft,
  range: InitiativeRange,
  today: ADate,
): TargetHint | null {
  const last = draft.checkpoints[draft.checkpoints.length - 1];
  switch (facts.tag) {
    case NamedEntityTag.METRIC: {
      const from =
        facts.startValue === null
          ? "It has no entries yet. It starts from the first one."
          : `It starts from ${numberName(facts.startValue)}.`;
      const isHeld = draft.holdForMonths !== "" && last.value !== "";
      const wrong =
        draft.side === InitiativeTargetSide.AT_MOST ? "above" : "below";
      return {
        text: isHeld
          ? `${from} An entry ${wrong} ${last.value} during the hold starts it again.`
          : from,
        isWarning: false,
      };
    }
    case NamedEntityTag.SMART_LIST:
      return {
        text: `${facts.done} of ${facts.all} items are done. Items you add later count too, so the percentage can go down.`,
        isWarning: false,
      };
    case NamedEntityTag.BIG_PLAN:
      if (facts.dueDate === null || !last.date || facts.dueDate <= last.date) {
        return null;
      }
      return {
        text: `The big plan itself is due on ${dayName(facts.dueDate)}, after this date.`,
        isWarning: true,
      };
    case NamedEntityTag.HABIT:
    case NamedEntityTag.CHORE: {
      if (draft.kind === InitiativeShareTarget.kind.SHARE) {
        return {
          text:
            draft.checkpoints.length > 1
              ? "Each date looks only at the stretch since the one before, so a slow start does not hold back a good summer."
              : "Of the times it is due, how many you do. Add checkpoints to get better in steps.",
          isWarning: false,
        };
      }
      return timesHint(facts, draft, range, today);
    }
  }
}

function timesHint(
  facts: RecurringFacts,
  draft: InitiativeTargetDraft,
  range: InitiativeRange,
  today: ADate,
): TargetHint | null {
  // Thrive makes the tasks that count, so no more come up in the days that are gone.
  const from = range.start > today ? range.start : today;
  for (const checkpoint of draft.checkpoints) {
    if (!checkpoint.date) {
      return null;
    }
    const due = timesDue(facts, range.start, checkpoint.date);
    if (Number(checkpoint.value) > due) {
      return {
        text: `${cadenceName(facts)}, it comes up only about ${due} times by ${dayName(checkpoint.date)}.`,
        isWarning: true,
      };
    }
  }
  const last = draft.checkpoints[draft.checkpoints.length - 1];
  const due = timesDue(facts, range.start, last.date);
  const left = timesDue(facts, from, last.date);
  return {
    text: `It adds up from the start of the initiative. ${cadenceName(facts)}, it comes up about ${due} times by then${
      left < due ? `, and about ${left} from now on` : ""
    }.`,
    isWarning: false,
  };
}
