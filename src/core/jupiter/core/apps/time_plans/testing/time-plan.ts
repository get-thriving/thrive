// A time plan for a test, as the WebAPI sends it (ADR 0027).
import type {
  ADate,
  EntityId,
  EntityName,
  TimePlan,
  Timestamp,
} from "@jupiter/webapi-client";
import { RecurringTaskPeriod, TimePlanSource } from "@jupiter/webapi-client";

/** The user's own plan of the week of Monday 15 June 2026, unless a test says. */
export function aTimePlan(
  refId: string,
  overrides: Partial<TimePlan> = {},
): TimePlan {
  return {
    ref_id: refId as EntityId,
    version: 1,
    archived: false,
    created_time: "2026-06-01T09:00:00Z" as Timestamp,
    last_modified_time: "2026-06-01T09:00:00Z" as Timestamp,
    name: "Weekly plan for 2026 W25" as EntityName,
    time_plan_domain_ref_id: "1",
    source: TimePlanSource.USER,
    right_now: "2026-06-15" as ADate,
    period: RecurringTaskPeriod.WEEKLY,
    timeline: "2026/Q2/Jun/W25",
    start_date: "2026-06-15" as ADate,
    end_date: "2026-06-21" as ADate,
    ...overrides,
  };
}
