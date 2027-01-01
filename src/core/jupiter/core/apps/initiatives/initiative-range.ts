import type { Initiative } from "@jupiter/webapi-client";

import {
  initiativeDateFirstDay,
  initiativeDateLastDay,
} from "#/core/apps/initiatives/initiative-date";
import type { InitiativeRange } from "#/core/apps/initiatives/sub/measure/target-draft";

/** The first and the last day of an initiative. */
export function initiativeRange(
  initiative: Pick<Initiative, "start_date" | "end_date">,
): InitiativeRange {
  return {
    start: initiativeDateFirstDay(initiative.start_date),
    end: initiativeDateLastDay(initiative.end_date),
  };
}
