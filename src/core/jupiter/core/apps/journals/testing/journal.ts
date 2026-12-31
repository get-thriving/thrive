// A journal for a test, as the WebAPI sends it (ADR 0027).
import type {
  ADate,
  EntityId,
  EntityName,
  Journal,
  JournalQuestion,
  JournalStats,
  Timestamp,
} from "@jupiter/webapi-client";
import { JournalSource, RecurringTaskPeriod } from "@jupiter/webapi-client";

/** The user's own weekly journal for the week of 2026-06-15. */
export function aJournal(
  refId: string,
  overrides: Partial<Journal> = {},
): Journal {
  return {
    ref_id: refId as EntityId,
    version: 1,
    archived: false,
    created_time: "2026-06-01T09:00:00Z" as Timestamp,
    last_modified_time: "2026-06-01T09:00:00Z" as Timestamp,
    name: `Journal ${refId}` as EntityName,
    journal_collection_ref_id: "1",
    source: JournalSource.USER,
    right_now: "2026-06-15" as ADate,
    period: RecurringTaskPeriod.WEEKLY,
    timeline: "2026/Q2/Jun/W25",
    ...overrides,
  };
}

/** What a journal's period came to: tasks and big plans done, and points. */
export function someJournalStats(
  tasksDone: number,
  bigPlansDone: number,
  points?: number,
): JournalStats {
  const score = { total_score: points };
  return {
    report: {
      global_inbox_tasks_summary: { done: { total_cnt: tasksDone } },
      global_big_plans_summary: { done_cnt: bigPlansDone },
      user_score_overview:
        points === undefined
          ? null
          : {
              daily_score: score,
              weekly_score: score,
              monthly_score: score,
              quarterly_score: score,
              yearly_score: score,
            },
    },
  } as unknown as JournalStats;
}

/** A weekly question of the user's journals. */
export function aJournalQuestion(
  refId: string,
  name: string,
  period: RecurringTaskPeriod = RecurringTaskPeriod.WEEKLY,
): JournalQuestion {
  return {
    ref_id: refId as EntityId,
    version: 1,
    archived: false,
    created_time: "2026-06-01T09:00:00Z" as Timestamp,
    last_modified_time: "2026-06-01T09:00:00Z" as Timestamp,
    name: name as EntityName,
    journal_collection_ref_id: "1",
    period,
  };
}
