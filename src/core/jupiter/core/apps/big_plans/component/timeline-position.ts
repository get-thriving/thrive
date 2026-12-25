import type { ADate, BigPlan } from "@jupiter/webapi-client";
import type { DateTime } from "luxon";

import { aDateToDate } from "#/core/common/adate";

/** Where a bar starts when a big plan has neither date, as a part of the year. */
const UNDATED_START = 0.45;
/** How long a bar is when a big plan has only one date, as a part of the year. */
const ONE_DATE_LENGTH = 0.1;
/** The least a bar takes on a small screen, so its name fits, and where it
 * starts at the latest, so that it does. */
const SMALL_SCREEN_MIN_WIDTH = 0.4;
const SMALL_SCREEN_MAX_START = 0.6;

/**
 * Where a date falls in the year a timeline shows, from 0 at its start to 1 at
 * its end. A date before the year is at its start, and one after at its end.
 */
export function computeMarkerPosition(thisYear: DateTime, date: ADate): number {
  const startOfYear = thisYear.startOf("year");
  // Avoids a really tricky bug on NYE.
  const endOfYear = startOfYear.endOf("year");
  const markerDate = aDateToDate(date);

  if (markerDate < startOfYear) {
    return 0;
  } else if (markerDate > endOfYear) {
    return 1;
  } else {
    return markerDate.ordinal / startOfYear.daysInYear;
  }
}

/**
 * The bar of a big plan on a timeline of a year: where it starts and how wide
 * it is, as parts of the year, and the same made big enough for a small
 * screen. A bar never has a negative width, and never runs past the year.
 */
export function computeBigPlanTimelinePosition(
  thisYear: DateTime,
  entry: BigPlan,
) {
  const end = entry.due_date
    ? computeMarkerPosition(thisYear, entry.due_date)
    : undefined;

  let leftMargin;
  if (entry.actionable_date) {
    leftMargin = computeMarkerPosition(thisYear, entry.actionable_date);
  } else if (end !== undefined) {
    // Only a due date: the bar leads up to it.
    leftMargin = Math.max(0, end - ONE_DATE_LENGTH);
  } else {
    leftMargin = UNDATED_START;
  }

  const rightMargin = end ?? Math.min(1, leftMargin + ONE_DATE_LENGTH);
  // Due before it is actionable, which the dates allow: a bar of nothing.
  const width = Math.max(0, rightMargin - leftMargin);

  const betterLeftMargin = Math.min(leftMargin, SMALL_SCREEN_MAX_START);
  const betterWidth = Math.min(
    Math.max(width, SMALL_SCREEN_MIN_WIDTH),
    1 - betterLeftMargin,
  );

  return { leftMargin, width, betterWidth, betterLeftMargin };
}
