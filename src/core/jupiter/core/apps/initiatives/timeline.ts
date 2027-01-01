/** Where initiatives go on a timeline, which is a scale of whole quarters. */
import type { ADate, Initiative } from "@jupiter/webapi-client";
import type { DateTime } from "luxon";

import { aDateToDate } from "#/core/common/adate";
import {
  initiativeDateFirstDay,
  initiativeDateLastDay,
} from "#/core/apps/initiatives/initiative-date";

/** The fewest quarters to show, so one short initiative is not the whole width. */
const MIN_QUARTERS = 4;
export interface InitiativeTimelineQuarter {
  /** Where it begins, as a part of the whole. */
  at: number;
  /** `Q2`, or the year for the first of one. */
  name: string;
}

export interface InitiativeTimeline {
  from: ADate;
  to: ADate;
  /** The quarters that are named. */
  quarters: InitiativeTimelineQuarter[];
}

/**
 * The timeline that all of some initiatives fit on, and today with them. With more
 * quarters than there is room to name, the years are named instead.
 */
export function initiativeTimeline(
  initiatives: Array<Pick<Initiative, "start_date" | "end_date">>,
  today: ADate,
  maxNames: number,
): InitiativeTimeline {
  const days = [
    today,
    ...initiatives.map((it) => initiativeDateFirstDay(it.start_date)),
    ...initiatives.map((it) => initiativeDateLastDay(it.end_date)),
  ].sort();
  const from = aDateToDate(days[0]).startOf("quarter");
  const last = aDateToDate(days[days.length - 1]).startOf("quarter");
  const count = Math.max(
    MIN_QUARTERS,
    Math.round(last.diff(from, "quarters").quarters) + 1,
  );
  const range = {
    from: from.toISODate() as ADate,
    to: from.plus({ quarters: count }).minus({ days: 1 }).toISODate() as ADate,
  };

  const all = Array.from({ length: count }, (_, index) =>
    from.plus({ quarters: index }),
  );
  const at = (quarter: DateTime) =>
    initiativeTimelinePosition(range, quarter.toISODate() as ADate);
  if (count <= maxNames) {
    return {
      ...range,
      quarters: all.map((quarter, index) => ({
        at: at(quarter),
        name:
          quarter.quarter === 1
            ? String(quarter.year)
            : index === 0
              ? `${quarter.year} Q${quarter.quarter}`
              : `Q${quarter.quarter}`,
      })),
    };
  }
  const years = all.filter((quarter) => quarter.quarter === 1);
  const every = Math.ceil(years.length / maxNames);
  return {
    ...range,
    quarters: years
      .filter((_, index) => index % every === 0)
      .map((year) => ({ at: at(year), name: String(year.year) })),
  };
}

/** Where the beginning of a day is on a timeline, from 0 to 1. */
export function initiativeTimelinePosition(
  timeline: Pick<InitiativeTimeline, "from" | "to">,
  day: ADate,
): number {
  const from = aDateToDate(timeline.from);
  const length = aDateToDate(timeline.to).diff(from, "days").days + 1;
  return Math.min(
    1,
    Math.max(0, aDateToDate(day).diff(from, "days").days / length),
  );
}

/** Where the bar of an initiative begins on a timeline, and how wide it is. */
export function initiativeTimelineBar(
  timeline: Pick<InitiativeTimeline, "from" | "to">,
  initiative: Pick<Initiative, "start_date" | "end_date">,
): { left: number; width: number } {
  const left = initiativeTimelinePosition(
    timeline,
    initiativeDateFirstDay(initiative.start_date),
  );
  const dayAfter = aDateToDate(initiativeDateLastDay(initiative.end_date))
    .plus({ days: 1 })
    .toISODate() as ADate;
  return {
    left,
    width: initiativeTimelinePosition(timeline, dayAfter) - left,
  };
}
