import type { ADate, InitiativeMeasureEntry } from "@jupiter/webapi-client";
import { InitiativeMetricTarget } from "@jupiter/webapi-client";

import type { InitiativeRange } from "#/core/apps/initiatives/sub/measure/target-draft";
import {
  holdEnds,
  targetToDraft,
} from "#/core/apps/initiatives/sub/measure/target-draft";
import { targetValueName } from "#/core/apps/initiatives/sub/measure/target-words";

export interface InitiativeHoldStep {
  until: ADate;
  isHolding: boolean;
  text: string;
}

/** What comes after the last checkpoint of a metric that is to be held there. */
export function initiativeHoldStep(
  entry: InitiativeMeasureEntry,
  range: InitiativeRange,
): InitiativeHoldStep | null {
  const { target } = entry.measure;
  if (target.kind !== InitiativeMetricTarget.kind.METRIC) {
    return null;
  }
  // Once it is being held, the WebAPI knows since when, which can be sooner.
  const holding = entry.progress?.holding_until;
  const until = holding ?? holdEnds(targetToDraft(target, range));
  if (!until) {
    return null;
  }
  const last = target.checkpoints[target.checkpoints.length - 1];
  return {
    until,
    isHolding: Boolean(holding),
    text: holding
      ? "Holding now"
      : `Starts at ${targetValueName(target.kind, last.value)}`,
  };
}
