/**
 * The month or quarter an initiative starts or ends in, as the WebAPI writes it:
 * `2027-07` or `2027-Q3`.
 */
import type { ADate, InitiativeDate } from "@jupiter/webapi-client";
import { DateTime } from "luxon";

import { dateToAdate } from "#/core/common/adate";

const MONTHS = [
  "Jan",
  "Feb",
  "Mar",
  "Apr",
  "May",
  "Jun",
  "Jul",
  "Aug",
  "Sep",
  "Oct",
  "Nov",
  "Dec",
];

/** A month or a quarter: a quarter has the months from `firstMonth` to `lastMonth`. */
interface InitiativeDateParts {
  year: number;
  quarter: number | null;
  firstMonth: number;
  lastMonth: number;
}

/** The month of a year, from 1 to 12. */
export function initiativeMonth(year: number, month: number): InitiativeDate {
  return `${year}-${String(month).padStart(2, "0")}`;
}

/** The quarter of a year, from 1 to 4. */
export function initiativeQuarter(
  year: number,
  quarter: number,
): InitiativeDate {
  return `${year}-Q${quarter}`;
}

/** The month a day is in. */
export function initiativeMonthOf(day: ADate): InitiativeDate {
  return day.slice(0, 7);
}

function partsOf(date: InitiativeDate): InitiativeDateParts {
  const year = Number(date.slice(0, 4));
  const unit = date.slice(5);
  if (unit.startsWith("Q")) {
    const quarter = Number(unit.slice(1));
    return {
      year,
      quarter,
      firstMonth: quarter * 3 - 2,
      lastMonth: quarter * 3,
    };
  }
  const month = Number(unit);
  return { year, quarter: null, firstMonth: month, lastMonth: month };
}

/** The year it is in. */
export function initiativeDateYear(date: InitiativeDate): number {
  return partsOf(date).year;
}

/** The first day of it, which is when an initiative that starts in it starts. */
export function initiativeDateFirstDay(date: InitiativeDate): ADate {
  const { year, firstMonth } = partsOf(date);
  return `${initiativeMonth(year, firstMonth)}-01`;
}

/** The last day of it, which is when an initiative that ends in it ends. */
export function initiativeDateLastDay(date: InitiativeDate): ADate {
  const { year, lastMonth } = partsOf(date);
  return dateToAdate(
    DateTime.local(year, lastMonth, 1).endOf("month") as DateTime<true>,
  );
}

function unitName(date: InitiativeDate): string {
  const { quarter, firstMonth } = partsOf(date);
  return quarter !== null ? `Q${quarter}` : MONTHS[firstMonth - 1];
}

/** How it reads: `Jul 2027` or `Q3 2027`. */
export function initiativeDateName(date: InitiativeDate): string {
  return `${unitName(date)} ${initiativeDateYear(date)}`;
}

/** How a start and an end read together: `Jan to Dec 2027`, `Q4 2026 to Q1 2027`. */
export function initiativeDatesName(
  start: InitiativeDate,
  end: InitiativeDate,
): string {
  if (start === end) {
    return initiativeDateName(start);
  }
  if (initiativeDateYear(start) === initiativeDateYear(end)) {
    return `${unitName(start)} to ${initiativeDateName(end)}`;
  }
  return `${initiativeDateName(start)} to ${initiativeDateName(end)}`;
}

/** A day as the targets write it: `1 Mar 2027`. */
export function dayName(day: ADate): string {
  return DateTime.fromISO(day).toFormat("d LLL yyyy", { locale: "en" });
}

/** A day with its year only when it is not the one of today: `1 Mar`. */
export function dayNameFrom(day: ADate, today: ADate): string {
  return day.slice(0, 4) === today.slice(0, 4)
    ? dayNameInYear(day)
    : dayName(day);
}

/** A day whose year is clear from what is around it: `1 Mar`. */
export function dayNameInYear(day: ADate): string {
  return DateTime.fromISO(day).toFormat("d LLL", { locale: "en" });
}
