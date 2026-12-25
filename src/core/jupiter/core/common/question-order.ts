import type { EntityId } from "@jupiter/webapi-client";
import { RecurringTaskPeriod } from "@jupiter/webapi-client";

/**
 * The questions of a journal or a time plan in the order the user put them,
 * those the order lacks last.
 */
export function sortQuestionsByOrder<Q extends { ref_id: EntityId }>(
  questions: Q[],
  order: EntityId[],
): Q[] {
  const place = (question: Q) => {
    const index = order.indexOf(question.ref_id);
    return index === -1 ? order.length : index;
  };
  return [...questions].sort((a, b) => place(a) - place(b));
}

/** The periods the questions are shown under, the longest first. */
export const QUESTION_PERIOD_DISPLAY_ORDER: RecurringTaskPeriod[] = [
  RecurringTaskPeriod.YEARLY,
  RecurringTaskPeriod.QUARTERLY,
  RecurringTaskPeriod.MONTHLY,
  RecurringTaskPeriod.WEEKLY,
  RecurringTaskPeriod.DAILY,
];
