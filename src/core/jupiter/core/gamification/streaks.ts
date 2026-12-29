import type {
  ADate,
  StreakRun,
  UserStreak,
  UserStreakAtDate,
  UserStreakOverview,
} from "@jupiter/webapi-client";

import { aDateToDate } from "#/core/common/adate";

/** What a day looks like in a streak. */
export type StreakDayKind =
  | "habit" // a habit was done, or any task if there are no habits
  | "task" // a task was done, but no habit
  | "vacation"
  | "missed"
  | "open" // today, with nothing done yet
  | "future";

/** How much of a streak today has: done, still to do, or let be. */
export type StreakLayerState = "lit" | "open" | "off";

// The first ones, and then every full year.
const MILESTONES = [7, 30, 100];
const YEAR = 365;

export function streakDays(streak: UserStreak): number {
  return streak.current_run?.days ?? 0;
}

export function daysText(days: number): string {
  return days === 1 ? "1 day" : `${days} days`;
}

export function streakLayerState(
  streak: UserStreak,
  overview: UserStreakOverview,
): StreakLayerState {
  if (streak.has_today) {
    return "lit";
  }
  return overview.vacation_until ? "off" : "open";
}

export function streakDayKind(
  day: UserStreakAtDate,
  overview: UserStreakOverview,
): StreakDayKind {
  if (day.inbox_task_cnt > 0) {
    return day.habit_inbox_task_cnt > 0 || !overview.any_habit
      ? "habit"
      : "task";
  }
  if (day.is_vacation) {
    return "vacation";
  }
  return day.date === overview.today ? "open" : "missed";
}

/**
 * One line on the streaks: well done for what today did, or a nudge for what it
 * still can do.
 */
export function streakStatus(overview: UserStreakOverview): string {
  const { any_task: anyTask, any_habit: anyHabit } = overview;
  if (anyTask.has_today) {
    if (!anyHabit) {
      return "Nice work, today counts!";
    }
    if (anyHabit.has_today) {
      return "Brilliant! A task and a habit, both done today.";
    }
    return anyHabit.current_run
      ? `Nice work, today counts! Do a habit too and make it ${anyHabit.current_run.days + 1} with a habit.`
      : "Nice work, today counts! Do a habit too and start a habit streak.";
  }
  if (overview.vacation_until) {
    return `Enjoy your time off! Your streaks are paused through ${aDateToDate(overview.vacation_until).toFormat("d MMMM")}.`;
  }
  if (anyTask.current_run) {
    return `Keep it going! Finish any task today to make it ${anyTask.current_run.days + 1}.`;
  }
  if (anyTask.last_run) {
    return `Ready for a new streak? Any task starts one, and last time you made it to ${daysText(anyTask.last_run.days)}!`;
  }
  return "Today's a great day to start a streak! Any task will do.";
}

/** A day, with its year if it is not in the one of today. */
export function streakDateText(date: ADate, today: ADate): string {
  const day = aDateToDate(date);
  return day.toFormat(
    day.year === aDateToDate(today).year ? "d LLL" : "d LLL yyyy",
  );
}

export function streakRunText(run: StreakRun, today: ADate): string {
  const start = streakDateText(run.start_date, today);
  return run.start_date === run.end_date
    ? start
    : `${start} to ${streakDateText(run.end_date, today)}`;
}

export function isStreakMilestone(days: number): boolean {
  return MILESTONES.includes(days) || (days > 0 && days % YEAR === 0);
}

/** How many days of a run it was paused on, and did not count. */
export function streakPausedDays(run: StreakRun): number {
  const start = aDateToDate(run.start_date);
  const end = aDateToDate(run.end_date);
  return Math.round(end.diff(start, "days").days) + 1 - run.days;
}

/** The streaks as they are on a day: one that starts has nothing done yet. */
export function streakOverviewOn(
  overview: UserStreakOverview,
  today: ADate,
): UserStreakOverview {
  if (overview.today >= today) {
    return overview;
  }
  return {
    today,
    any_task: { ...overview.any_task, has_today: false },
    any_habit: overview.any_habit && {
      ...overview.any_habit,
      has_today: false,
    },
    vacation_until:
      overview.vacation_until && overview.vacation_until >= today
        ? overview.vacation_until
        : null,
  };
}
