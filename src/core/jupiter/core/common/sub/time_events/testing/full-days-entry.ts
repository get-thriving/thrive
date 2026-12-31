// A full-days time event for a test, as the WebAPI sends it with what it is
// for (ADR 0027): a vacation, unless the test says otherwise.
import type {
  ADate,
  EntityId,
  EntityLink,
  EntityName,
  TimeEventFullDaysBlock,
  Timestamp,
  VacationEntry,
} from "@jupiter/webapi-client";

import type { CombinedTimeEventFullDaysEntry } from "#/core/common/sub/time_events/time-event";

export function aFullDaysBlock(
  overrides: Partial<TimeEventFullDaysBlock> = {},
): TimeEventFullDaysBlock {
  return {
    ref_id: "11" as EntityId,
    version: 1,
    archived: false,
    created_time: "2026-01-01T09:00:00Z" as Timestamp,
    last_modified_time: "2026-01-01T09:00:00Z" as Timestamp,
    name: "Block" as EntityName,
    time_event_domain_ref_id: "1",
    owner: "Vacation:std:4" as EntityLink,
    start_date: "2026-06-01" as ADate,
    duration_days: 7,
    end_date: "2026-06-08" as ADate,
    ...overrides,
  } as TimeEventFullDaysBlock;
}

export function aFullDaysEntry(
  overrides: Partial<CombinedTimeEventFullDaysEntry> = {},
): CombinedTimeEventFullDaysEntry {
  return {
    time_event: aFullDaysBlock(),
    entry: {
      vacation: { name: "Summer in Crete" },
    } as unknown as VacationEntry,
    ...overrides,
  };
}
