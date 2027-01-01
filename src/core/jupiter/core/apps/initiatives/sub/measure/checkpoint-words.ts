import type {
  ADate,
  InitiativeCheckpointProgress,
} from "@jupiter/webapi-client";
import { InitiativeCheckpointState } from "@jupiter/webapi-client";

import { aDateToDate } from "#/core/common/adate";
import { dayNameFrom } from "#/core/apps/initiatives/initiative-date";
import type { InitiativeTargetKind } from "#/core/apps/initiatives/sub/measure/target-draft";
import { targetValueName } from "#/core/apps/initiatives/sub/measure/target-words";

/** How a checkpoint went, or when it is: `90 on 22 Feb`, `Next, in 75 days`. */
export function checkpointWords(
  kind: InitiativeTargetKind,
  checkpoint: InitiativeCheckpointProgress,
  today: ADate,
): string {
  switch (checkpoint.state) {
    case InitiativeCheckpointState.NEXT: {
      const days = Math.round(
        aDateToDate(checkpoint.date).diff(aDateToDate(today), "days").days,
      );
      if (days <= 0) {
        return "Next, today";
      }
      return `Next, in ${days} ${days === 1 ? "day" : "days"}`;
    }
    case InitiativeCheckpointState.LATER:
      return "Later";
    case InitiativeCheckpointState.SKIPPED:
      return "Nothing was due";
    case InitiativeCheckpointState.REACHED:
    case InitiativeCheckpointState.MISSED: {
      if (checkpoint.actual === null || checkpoint.actual === undefined) {
        return "Nothing there";
      }
      const actual = targetValueName(kind, checkpoint.actual);
      if (checkpoint.actual_on) {
        return `${actual} on ${dayNameFrom(checkpoint.actual_on, today)}`;
      }
      return checkpoint.total_cnt
        ? `${checkpoint.done_cnt} of ${checkpoint.total_cnt}, ${actual}`
        : actual;
    }
  }
}
