import type {
  ADate,
  CalendarEventsStats,
  CalendarEventsStatsPerSubperiod,
  RecurringTaskPeriod,
} from "@jupiter/webapi-client";

/** The stats of one sub-period, with no events when the stats leave it out. */
export function statsForSubperiod(
  stats: CalendarEventsStats,
  period: RecurringTaskPeriod,
  periodStartDate: string,
): CalendarEventsStatsPerSubperiod {
  return (
    stats.per_subperiod.find(
      (s) => s.period_start_date === periodStartDate,
    ) ?? {
      period,
      period_start_date: periodStartDate as ADate,
      schedule_event_full_days_cnt: 0,
      schedule_event_in_day_cnt: 0,
      big_plan_cnt: 0,
      todo_task_cnt: 0,
      habit_cnt: 0,
      chore_cnt: 0,
      time_plan_activity_cnt: 0,
      person_birthday_cnt: 0,
      vacation_cnt: 0,
      big_plan_milestone_cnt: 0,
    }
  );
}
