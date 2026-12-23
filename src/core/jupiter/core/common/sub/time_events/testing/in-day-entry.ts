// An in-day time event for a test, as the WebAPI sends it with what it is for
// (ADR 0027): an event of a schedule, unless the test says otherwise.
import type {
  ADate,
  EntityId,
  EntityLink,
  EntityName,
  ScheduleInDayEventEntry,
  TimeEventInDayBlock,
  TimeInDay,
  Timestamp,
} from "@jupiter/webapi-client";

import type { CombinedTimeEventInDayEntry } from "#/core/common/sub/time_events/time-event";

export function anInDayBlock(
  overrides: Partial<TimeEventInDayBlock> = {},
): TimeEventInDayBlock {
  return {
    ref_id: "21" as EntityId,
    version: 1,
    archived: false,
    created_time: "2026-01-01T09:00:00Z" as Timestamp,
    last_modified_time: "2026-01-01T09:00:00Z" as Timestamp,
    name: "Block" as EntityName,
    time_event_domain_ref_id: "1",
    owner: "ScheduleEventInDay:std:5" as EntityLink,
    start_date: "2026-06-15" as ADate,
    start_time_in_day: "09:30" as TimeInDay,
    duration_mins: 45,
    ...overrides,
  } as TimeEventInDayBlock;
}

export function anInDayEntry(
  overrides: Partial<CombinedTimeEventInDayEntry> = {},
): CombinedTimeEventInDayEntry {
  return {
    time_event_in_tz: anInDayBlock(),
    entry: {
      event: { name: "Stand-up" },
      location: { name: "Office" },
    } as unknown as ScheduleInDayEventEntry,
    ...overrides,
  };
}
