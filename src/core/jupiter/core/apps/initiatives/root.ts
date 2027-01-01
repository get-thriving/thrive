import type {
  Initiative,
  InitiativeFindResultEntry,
} from "@jupiter/webapi-client";

import {
  initiativeDateFirstDay,
  initiativeDateLastDay,
} from "#/core/apps/initiatives/initiative-date";
import { initiativeStatusOrder } from "#/core/apps/initiatives/status";

/**
 * Those in progress first and the finished ones last, and then by when they start,
 * when they end and their name.
 */
export function sortInitiativesNaturally(
  entries: InitiativeFindResultEntry[],
): InitiativeFindResultEntry[] {
  const keyOf = ({ initiative }: { initiative: Initiative }) =>
    [
      initiativeStatusOrder(initiative.status),
      initiativeDateFirstDay(initiative.start_date),
      initiativeDateLastDay(initiative.end_date),
      initiative.name,
    ].join(" ");
  return [...entries].sort((a, b) => keyOf(a).localeCompare(keyOf(b)));
}
