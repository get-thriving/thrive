import type { ADate, Initiative } from "@jupiter/webapi-client";
import { InitiativeStatus } from "@jupiter/webapi-client";

import {
  dayName,
  initiativeDateFirstDay,
  initiativeDateLastDay,
} from "#/core/apps/initiatives/initiative-date";

export function initiativeStatusName(status: InitiativeStatus): string {
  switch (status) {
    case InitiativeStatus.NOT_STARTED:
      return "Not started";
    case InitiativeStatus.IN_PROGRESS:
      return "In progress";
    case InitiativeStatus.FINISHED:
      return "Finished";
  }
}

/** The order of the statuses in a list: what is going on first, what is over last. */
export function initiativeStatusOrder(status: InitiativeStatus): number {
  switch (status) {
    case InitiativeStatus.IN_PROGRESS:
      return 0;
    case InitiativeStatus.NOT_STARTED:
      return 1;
    case InitiativeStatus.FINISHED:
      return 2;
  }
}

/** A change of status to offer, and why. */
export interface InitiativeStatusOffer {
  why: string;
  text: string;
  to: InitiativeStatus;
}

/**
 * The change to offer when the status is out of step with the dates, if it is.
 * Thrive never makes the change itself (RFC 0002).
 */
export function initiativeStatusOffer(
  initiative: Pick<Initiative, "start_date" | "end_date">,
  status: InitiativeStatus,
  today: ADate,
): InitiativeStatusOffer | null {
  const start = initiativeDateFirstDay(initiative.start_date);
  const end = initiativeDateLastDay(initiative.end_date);
  if (status !== InitiativeStatus.FINISHED && end < today) {
    return {
      why: `It ended on ${dayName(end)} and is not finished.`,
      text: "Mark finished",
      to: InitiativeStatus.FINISHED,
    };
  }
  if (status === InitiativeStatus.NOT_STARTED && start <= today) {
    return {
      why: `Its start, ${dayName(start)}, has come and it is not started.`,
      text: "Start it",
      to: InitiativeStatus.IN_PROGRESS,
    };
  }
  return null;
}
