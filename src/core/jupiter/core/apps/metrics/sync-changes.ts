/**
 * What a sync of a metric would carry to its collection tasks (ADR 0029):
 * each of the fields its tasks copy that differs between what they were last
 * made from, `metric.synced`, and the metric as it is now.
 */
import type {
  Metric,
  MetricUpdateArgs,
  RecurringTaskGenParams,
} from "@jupiter/webapi-client";

import { periodName } from "#/core/common/recurring-task-period";
import { noSchedulingParamsUpdateArgs } from "#/core/common/scheduling-params-form";
import type { SyncChange } from "#/core/common/sync-change";
import { SyncChanges } from "#/core/common/sync-change";

const collected = (params: RecurringTaskGenParams | null | undefined) =>
  params ? periodName(params.period) : "not collected";

/** The changes a sync would make, in the order the editor shows the rows. */
export function metricSyncChanges(metric: Metric): SyncChange[] {
  const was = metric.synced.collection_params ?? null;
  const is = metric.collection_params ?? null;
  const changes = new SyncChanges().add(
    "Collected",
    collected(was),
    collected(is),
  );
  if (was === null || is === null) {
    // Its tasks start or stop: their name and the rest come with that.
    return is === null
      ? changes.all
      : changes.add("Name", metric.synced.name, metric.name).all;
  }
  return changes.addRecurringTask(
    { name: metric.synced.name, is_key: false, gen_params: was },
    { name: metric.name, is_key: false, gen_params: is },
  ).all;
}

/**
 * The update that puts a metric back as its tasks have it: what they were
 * last made from, which leaves it in sync again with nothing to make.
 */
export function metricPutBackUpdateArgs(metric: Metric): MetricUpdateArgs {
  const synced = metric.synced;
  const was = synced.collection_params ?? null;
  const to = <T>(value: T) => ({ should_change: true, value });
  return {
    ref_id: metric.ref_id,
    name: to(synced.name),
    is_key: { should_change: false },
    icon: { should_change: false },
    metric_direction: { should_change: false },
    collection_period: to(was?.period ?? null),
    collection_eisen: to(was?.eisen ?? null),
    collection_difficulty: to(was?.difficulty ?? null),
    collection_actionable_from_day: to(was?.actionable_from_day ?? null),
    collection_actionable_from_month: to(was?.actionable_from_month ?? null),
    collection_due_at_day: to(was?.due_at_day ?? null),
    collection_due_at_month: to(was?.due_at_month ?? null),
    ...noSchedulingParamsUpdateArgs(),
  };
}
