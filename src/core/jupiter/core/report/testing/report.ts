// A report for a period, as the WebUI gets it (ADR 0027).
import type {
  ADate,
  EntityId,
  EntityName,
  InboxTasksSummary,
  ReportPeriodResult,
  WorkableSummary,
} from "@jupiter/webapi-client";
import { RecurringTaskPeriod } from "@jupiter/webapi-client";

import { TODO_TASK } from "#/core/common/sub/inbox_tasks/parent-link-namespace";

/** Big plans worked on: `[created, not started, working, not done, done]`. */
export function aWorkableSummary(
  counts: [number, number, number, number, number] = [0, 0, 0, 0, 0],
  doneBigPlans: Array<[string, string]> = [],
): WorkableSummary {
  const [created, notStarted, working, notDone, done] = counts;
  return {
    created_cnt: created,
    not_started_cnt: notStarted,
    working_cnt: working,
    not_done_cnt: notDone,
    done_cnt: done,
    not_done_big_plans: [],
    done_big_plans: doneBigPlans.map(([refId, name]) => ({
      ref_id: refId as EntityId,
      name: name as never,
    })),
  };
}

/** Tasks worked on, `[created, not started, working, not done, done]`, all of one source. */
export function anInboxTasksSummary(
  source: string,
  counts: [number, number, number, number, number],
): InboxTasksSummary {
  const [created, notStarted, working, notDone, done] = counts;
  const of = (count: number) => ({
    total_cnt: count,
    per_source_cnt: [{ source, count }],
  });
  return {
    created: of(created),
    not_started: of(notStarted),
    working: of(working),
    not_done: of(notDone),
    done: of(done),
  };
}

/** A summary of the work on a habit or chore, by its counts. */
export function aRecurringSummary(done: number, notDone: number) {
  return {
    created_cnt: done + notDone,
    not_started_cnt: 0,
    working_cnt: 0,
    not_done_cnt: notDone,
    not_done_ratio: notDone / Math.max(1, done + notDone),
    done_cnt: done,
    done_ratio: done / Math.max(1, done + notDone),
    streak_plot: "",
  };
}

/** A weekly report for the week of 2026-06-15, with nothing in it. */
export function aReport(
  overrides: Partial<ReportPeriodResult> = {},
): ReportPeriodResult {
  return {
    today: "2026-06-15" as ADate,
    period: RecurringTaskPeriod.WEEKLY,
    sources: [],
    breakdowns: [],
    global_inbox_tasks_summary: anInboxTasksSummary(TODO_TASK, [0, 0, 0, 0, 0]),
    global_big_plans_summary: aWorkableSummary(),
    per_aspect_breakdown: [],
    per_goal_breakdown: [],
    per_period_breakdown: [],
    per_habit_breakdown: [],
    per_chore_breakdown: [],
    per_big_plan_breakdown: [],
    ...overrides,
  };
}

/** Its name, as the report's items carry it. */
export function named(name: string): EntityName {
  return name as EntityName;
}
