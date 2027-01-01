import type { ADate, Initiative } from "@jupiter/webapi-client";

import { aDateToDate } from "#/core/common/adate";
import {
  initiativeDateFirstDay,
  initiativeDateLastDay,
} from "#/core/apps/initiatives/initiative-date";

/** How much of the time of an initiative has passed. */
export interface InitiativeTimePassed {
  /** From 0 to 100. */
  percent: number;
  passed: string;
  left: string;
}

function inWeeks(days: number): string {
  if (days < 14) {
    return days === 1 ? "1 day" : `${days} days`;
  }
  return `${Math.round(days / 7)} weeks`;
}

/** How long ago an initiative started and how long it has left, today included. */
export function initiativeTimePassed(
  initiative: Pick<Initiative, "start_date" | "end_date">,
  today: ADate,
): InitiativeTimePassed {
  const start = aDateToDate(initiativeDateFirstDay(initiative.start_date));
  const end = aDateToDate(initiativeDateLastDay(initiative.end_date));
  const now = aDateToDate(today);
  const length = Math.round(end.diff(start, "days").days) + 1;
  const passed = Math.round(now.diff(start, "days").days);
  const all = `${inWeeks(length)} long`;
  if (passed < 0) {
    return { percent: 0, passed: `Starts in ${inWeeks(-passed)}`, left: all };
  }
  if (passed >= length) {
    const over = passed - length + 1;
    return { percent: 100, passed: all, left: `Ended ${inWeeks(over)} ago` };
  }
  return {
    percent: (100 * passed) / length,
    passed: `${inWeeks(passed)} in`,
    left: `${inWeeks(length - passed)} left`,
  };
}
