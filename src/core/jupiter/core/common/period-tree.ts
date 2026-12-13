import type { ADate } from "@jupiter/webapi-client";
import { RecurringTaskPeriod } from "@jupiter/webapi-client";
import type { DateTime } from "luxon";

import { aDateToDate, dateToAdate } from "#/core/common/adate";
import { comparePeriods } from "#/core/common/recurring-task-period";

/** The stretch of days a period that holds a date covers, both ends in. */
export interface PeriodRange {
  start: ADate;
  end: ADate;
}

function luxonUnit(
  period: RecurringTaskPeriod,
): "day" | "week" | "month" | "quarter" | "year" {
  switch (period) {
    case RecurringTaskPeriod.DAILY:
      return "day";
    case RecurringTaskPeriod.WEEKLY:
      return "week";
    case RecurringTaskPeriod.MONTHLY:
      return "month";
    case RecurringTaskPeriod.QUARTERLY:
      return "quarter";
    case RecurringTaskPeriod.YEARLY:
      return "year";
  }
}

function rangeOf(period: RecurringTaskPeriod, date: DateTime): PeriodRange {
  // Weeks start on Monday, as the ones of the timelines (ISO weeks).
  const unit = luxonUnit(period);
  return {
    start: dateToAdate(date.startOf(unit) as DateTime<true>),
    end: dateToAdate(date.endOf(unit) as DateTime<true>),
  };
}

/** The days of the period that holds `date`. */
export function periodRange(
  period: RecurringTaskPeriod,
  date: ADate,
): PeriodRange {
  return rangeOf(period, aDateToDate(date));
}

/** Whether the period that holds `rightNow` also holds `date`. */
export function periodHolds(
  period: RecurringTaskPeriod,
  rightNow: ADate,
  date: ADate,
): boolean {
  const range = periodRange(period, rightNow);
  return range.start <= date && date <= range.end;
}

/** Something that is about one period: a journal, a time plan. */
export interface PeriodTreeItem<T> {
  entity: T;
  period: RecurringTaskPeriod;
  rightNow: ADate;
}

/**
 * One period of the tree: the year 2026, its fourth quarter, a week of it.
 * It holds what is about that period, which is nothing for a period that is
 * there only to hold others, or to offer to make one for it.
 */
export interface PeriodTreeNode<T> {
  key: string;
  period: RecurringTaskPeriod;
  start: ADate;
  end: ADate;
  entities: T[];
  children: PeriodTreeNode<T>[];
}

/**
 * What a list of journals or plans is grouped by, whatever periods they are
 * about: the years, and the months in them. The quarters and weeks have a level
 * when something is about them.
 */
export const BY_YEAR_AND_MONTH: Array<RecurringTaskPeriod> = [
  RecurringTaskPeriod.YEARLY,
  RecurringTaskPeriod.MONTHLY,
];

/** A period to show even with nothing in it, such as one to make. */
export interface PeriodTreePlace {
  period: RecurringTaskPeriod;
  date: ADate;
}

const PERIODS_FROM_LONGEST = [
  RecurringTaskPeriod.YEARLY,
  RecurringTaskPeriod.QUARTERLY,
  RecurringTaskPeriod.MONTHLY,
  RecurringTaskPeriod.WEEKLY,
  RecurringTaskPeriod.DAILY,
];

function nodeKey(period: RecurringTaskPeriod, start: ADate): string {
  return `${period}:${start}`;
}

/**
 * Lays out things about periods as a tree: years hold quarters, quarters hold
 * months, months hold weeks, weeks hold days. A week belongs to the month it
 * starts in, as its timeline does.
 *
 * Only the kinds of periods that something is about have a level, along with
 * those of `groupBy`, so daily journals sit right under the months when there
 * are no weekly ones. Within those levels a period with nothing of its own is
 * still there, empty, to hold what is under it. The newest come first, at
 * every level.
 */
export function buildPeriodTree<T>(
  items: Array<PeriodTreeItem<T>>,
  places: Array<PeriodTreePlace> = [],
  groupBy: Array<RecurringTaskPeriod> = [],
): Array<PeriodTreeNode<T>> {
  const levels = new Set<RecurringTaskPeriod>([
    ...items.map((item) => item.period),
    ...places.map((place) => place.period),
    ...groupBy,
  ]);
  const nodes = new Map<string, PeriodTreeNode<T>>();
  const roots: Array<PeriodTreeNode<T>> = [];

  function parentLevel(
    period: RecurringTaskPeriod,
  ): RecurringTaskPeriod | undefined {
    // The nearest longer period that there is a level for.
    const longer = PERIODS_FROM_LONGEST.filter(
      (level) => comparePeriods(level, period) > 0 && levels.has(level),
    );
    return longer[longer.length - 1];
  }

  function nodeFor(
    period: RecurringTaskPeriod,
    date: ADate,
  ): PeriodTreeNode<T> {
    const range = periodRange(period, date);
    const key = nodeKey(period, range.start);
    const existing = nodes.get(key);
    if (existing !== undefined) {
      return existing;
    }
    const node: PeriodTreeNode<T> = {
      key,
      period,
      start: range.start,
      end: range.end,
      entities: [],
      children: [],
    };
    nodes.set(key, node);
    const above = parentLevel(period);
    if (above === undefined) {
      roots.push(node);
    } else {
      nodeFor(above, range.start).children.push(node);
    }
    return node;
  }

  for (const item of items) {
    nodeFor(item.period, item.rightNow).entities.push(item.entity);
  }
  for (const place of places) {
    nodeFor(place.period, place.date);
  }

  function sortNewestFirst(level: Array<PeriodTreeNode<T>>) {
    level.sort((a, b) =>
      a.start === b.start
        ? comparePeriods(b.period, a.period)
        : a.start < b.start
          ? 1
          : -1,
    );
    for (const node of level) {
      sortNewestFirst(node.children);
    }
  }
  sortNewestFirst(roots);

  return roots;
}

/**
 * The thing to open when a list of them is opened with none chosen: the
 * newest that is not about the future, and of two about the same day the one
 * about the shorter period. Those of `preferred` go first, when there are any.
 */
export function pickLatest<T>(
  items: Array<PeriodTreeItem<T>>,
  today: ADate,
  preferred: (entity: T) => boolean = () => true,
): T | undefined {
  const own = items.filter((item) => preferred(item.entity));
  const pool = own.length > 0 ? own : items;
  const started = pool.filter((item) => item.rightNow <= today);
  const candidates = started.length > 0 ? started : pool;
  const sorted = [...candidates].sort((a, b) =>
    a.rightNow === b.rightNow
      ? comparePeriods(a.period, b.period)
      : a.rightNow < b.rightNow
        ? 1
        : -1,
  );
  return sorted[0]?.entity;
}
