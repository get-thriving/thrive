// Schedule streams, events and exports for a test, as the WebAPI sends them (ADR 0027).
import type {
  EntityId,
  ScheduleEventFullDays,
  ScheduleEventFullDaysName,
  ScheduleEventInDay,
  ScheduleEventInDayName,
  ScheduleExport,
  ScheduleExportName,
  ScheduleStreamName,
  ScheduleStreamSummary,
  Timestamp,
} from "@jupiter/webapi-client";
import {
  ScheduleStreamColor,
  ScheduleStreamSource,
} from "@jupiter/webapi-client";

const CREATED = "2026-06-01T09:00:00Z" as Timestamp;

/** A stream of the user's own, or one read from an outside calendar. */
export function aStream(
  refId: string,
  name: string,
  overrides: Partial<ScheduleStreamSummary> = {},
): ScheduleStreamSummary {
  return {
    ref_id: refId as EntityId,
    source: ScheduleStreamSource.USER,
    name: name as ScheduleStreamName,
    color: ScheduleStreamColor.BLUE,
    ...overrides,
  };
}

/** A full days event, the user's own, in stream 1. */
export function aFullDaysEvent(
  refId: string,
  overrides: Partial<ScheduleEventFullDays> = {},
): ScheduleEventFullDays {
  return {
    ref_id: refId as EntityId,
    version: 1,
    archived: false,
    created_time: CREATED,
    last_modified_time: CREATED,
    name: "Conference" as ScheduleEventFullDaysName,
    schedule_domain_ref_id: "1",
    schedule_stream_ref_id: "1" as EntityId,
    source: ScheduleStreamSource.USER,
    ...overrides,
  };
}

/** An in day event, the user's own, in stream 1. */
export function anInDayEvent(
  refId: string,
  overrides: Partial<ScheduleEventInDay> = {},
): ScheduleEventInDay {
  return {
    ref_id: refId as EntityId,
    version: 1,
    archived: false,
    created_time: CREATED,
    last_modified_time: CREATED,
    name: "Dentist" as ScheduleEventInDayName,
    schedule_domain_ref_id: "1",
    schedule_stream_ref_id: "1" as EntityId,
    source: ScheduleStreamSource.USER,
    ...overrides,
  };
}

/** An export of the user's streams 1 and 2, read from a link of its own. */
export function anExport(
  refId: string,
  overrides: Partial<ScheduleExport> = {},
): ScheduleExport {
  return {
    ref_id: refId as EntityId,
    version: 1,
    archived: false,
    created_time: CREATED,
    last_modified_time: CREATED,
    name: "Work calendar" as ScheduleExportName,
    schedule_domain_ref_id: "1",
    external_id: "f00d",
    schedule_stream_ref_ids: ["1" as EntityId, "2" as EntityId],
    ...overrides,
  };
}
