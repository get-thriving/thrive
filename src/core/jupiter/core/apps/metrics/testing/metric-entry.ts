// A metric entry for a test, as the WebAPI sends it (ADR 0027).
import type {
  ADate,
  EntityId,
  EntityName,
  MetricEntry,
  Timestamp,
} from "@jupiter/webapi-client";

/** 72.5 of metric 1, collected on 2026-06-12. */
export function aMetricEntry(
  refId: string,
  overrides: Partial<MetricEntry> = {},
): MetricEntry {
  return {
    ref_id: refId as EntityId,
    version: 1,
    archived: false,
    created_time: "2026-06-12T09:00:00Z" as Timestamp,
    last_modified_time: "2026-06-12T09:00:00Z" as Timestamp,
    name: `Entry ${refId}` as EntityName,
    metric_ref_id: "1",
    collection_time: "2026-06-12" as ADate,
    value: 72.5,
    ...overrides,
  };
}
