import type { InitiativeMeasureEntry } from "@jupiter/webapi-client";
import {
  InitiativeBigPlanTarget,
  InitiativeMetricTarget,
  InitiativeShareTarget,
  InitiativeTimesTarget,
} from "@jupiter/webapi-client";

/**
 * Where the checkpoints before the last are on the bar of an outcome or an effort,
 * from 0 to 100. A share has none: its bar is about the stretch it is in.
 */
export function checkpointMarks(entry: InitiativeMeasureEntry): number[] {
  const { target } = entry.measure;
  if (
    target.kind === InitiativeBigPlanTarget.kind.BIG_PLAN ||
    target.kind === InitiativeShareTarget.kind.SHARE
  ) {
    return [];
  }
  const values = target.checkpoints.map(({ value }) => value);
  const from =
    target.kind === InitiativeMetricTarget.kind.METRIC
      ? entry.progress?.start_value
      : 0;
  const to =
    target.kind === InitiativeMetricTarget.kind.METRIC ||
    target.kind === InitiativeTimesTarget.kind.TIMES
      ? values[values.length - 1]
      : 100;
  if (from === null || from === undefined || from === to) {
    return [];
  }
  return values
    .slice(0, -1)
    .map((value) => (100 * (value - from)) / (to - from))
    .filter((percent) => percent > 0 && percent < 100);
}
