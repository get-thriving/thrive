// A user's streaks, as the WebUI gets them (ADR 0027).
import type {
  ADate,
  StreakRun,
  UserStreak,
  UserStreakAtDate,
  UserStreakHistory,
  UserStreakOverview,
} from "@jupiter/webapi-client";
import { DateTime } from "luxon";

// The day the tests are on, a Monday.
const TODAY = "2026-06-15";

function daysBefore(days: number, day: string = TODAY): ADate {
  return DateTime.fromISO(day).minus({ days }).toISODate() as ADate;
}

/** A run of so many days, none of them paused, up to one. */
export function aRun(days: number, end: string = TODAY): StreakRun {
  return { days, start_date: daysBefore(days - 1, end), end_date: end };
}

/**
 * A streak at so many days, up to today or, if today has nothing yet, to
 * yesterday. Its best is 41 days, a while ago.
 */
export function aStreak(
  days: number,
  hasToday = true,
  overrides: Partial<UserStreak> = {},
): UserStreak {
  return {
    current_run: days > 0 ? aRun(days, daysBefore(hasToday ? 0 : 1)) : null,
    last_run: null,
    best_run: { days: 41, start_date: "2026-01-03", end_date: "2026-02-12" },
    has_today: hasToday,
    ...overrides,
  };
}

/** Day 25 of any task, and day 5 of any habit, with today in both. */
export function aStreakOverview(
  overrides: Partial<UserStreakOverview> = {},
): UserStreakOverview {
  return {
    today: TODAY,
    any_task: aStreak(25),
    any_habit: aStreak(5),
    vacation_until: null,
    ...overrides,
  };
}

/** A day with so many tasks done on it, some of them of habits. */
export function aStreakDay(
  date: string,
  tasks = 0,
  habits = 0,
  isVacation = false,
): UserStreakAtDate {
  return {
    date,
    inbox_task_cnt: tasks,
    habit_inbox_task_cnt: habits,
    is_vacation: isVacation,
  };
}

/** Thirteen weeks up to a day, with a habit done on each day but the last. */
export function aStreakHistory(today: string = TODAY): UserStreakHistory {
  const count = 12 * 7 + DateTime.fromISO(today).weekday;
  return {
    days: Array.from({ length: count }, (_, idx) => {
      const date = daysBefore(count - 1 - idx, today);
      return date === today ? aStreakDay(date) : aStreakDay(date, 2, 1);
    }),
  };
}
