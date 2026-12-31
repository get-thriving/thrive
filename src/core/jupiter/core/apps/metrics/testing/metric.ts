// A metric for a test, as the WebAPI sends it (ADR 0027).
import type {
  EntityId,
  Metric,
  MetricName,
  Timestamp,
} from "@jupiter/webapi-client";
import { MetricDirection, Schedulability } from "@jupiter/webapi-client";

/** "Weight", a metric where down is good, collected by hand. */
export function aMetric(
  refId: string,
  overrides: Partial<Metric> = {},
): Metric {
  const metric: Omit<Metric, "synced"> = {
    ref_id: refId as EntityId,
    version: 1,
    archived: false,
    created_time: "2026-06-01T09:00:00Z" as Timestamp,
    last_modified_time: "2026-06-01T09:00:00Z" as Timestamp,
    name: "Weight" as MetricName,
    metric_collection_ref_id: "1",
    is_key: false,
    icon: null,
    collection_params: null,
    scheduling_params: { schedulability: Schedulability.NOT_SCHEDULABLE },
    metric_unit: null,
    metric_direction: MetricDirection.DOWN_IS_GOOD,
    sync_pending_since: null,
    ...overrides,
  };
  // In sync: its tasks were made from what it is.
  return {
    synced: {
      name: metric.name,
      collection_params: metric.collection_params,
      synced_time: metric.last_modified_time,
    },
    ...metric,
  };
}
