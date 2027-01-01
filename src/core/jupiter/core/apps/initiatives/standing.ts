import type {
  Initiative,
  InitiativeMeasureEntry,
} from "@jupiter/webapi-client";
import {
  InitiativeProgressState,
  InitiativeStatus,
} from "@jupiter/webapi-client";

import { initiativeStatusName } from "#/core/apps/initiatives/status";

/** What the color of something about an initiative says. */
export type InitiativeTone = "good" | "done" | "warning" | "bad" | "neutral";

/** In a few words, how an initiative is going. */
export interface InitiativeStanding {
  text: string;
  tone: InitiativeTone;
}

/** How many of the outcomes and efforts of an initiative are in each state. */
export function countInitiativeStates(
  measures: InitiativeMeasureEntry[],
): Record<InitiativeProgressState, number> {
  const counts = Object.fromEntries(
    Object.values(InitiativeProgressState).map((state) => [state, 0]),
  ) as Record<InitiativeProgressState, number>;
  for (const { progress } of measures) {
    if (progress) {
      counts[progress.state] += 1;
    }
  }
  return counts;
}

/**
 * How an initiative is going, for a list: one in progress by its targets, the worst
 * of them first, and the others by their status.
 */
export function initiativeStanding(
  initiative: Pick<Initiative, "status">,
  measures: InitiativeMeasureEntry[],
): InitiativeStanding {
  const counts = countInitiativeStates(measures);
  if (initiative.status === InitiativeStatus.NOT_STARTED) {
    return { text: initiativeStatusName(initiative.status), tone: "neutral" };
  }
  if (initiative.status === InitiativeStatus.FINISHED) {
    const reached = counts[InitiativeProgressState.REACHED];
    return {
      text:
        measures.length === 0
          ? "Finished"
          : `Finished, ${reached} of ${measures.length}`,
      tone: "done",
    };
  }
  if (measures.length === 0) {
    return { text: "No targets", tone: "neutral" };
  }
  const missed = counts[InitiativeProgressState.MISSED];
  const behind = counts[InitiativeProgressState.BEHIND];
  if (missed > 0) {
    return {
      text:
        behind > 0 ? `${missed} missed, ${behind} behind` : `${missed} missed`,
      tone: "bad",
    };
  }
  if (behind > 0) {
    return { text: `${behind} behind`, tone: "warning" };
  }
  if (counts[InitiativeProgressState.REACHED] === measures.length) {
    return { text: "All reached", tone: "done" };
  }
  const waiting =
    counts[InitiativeProgressState.NOT_STARTED] +
    counts[InitiativeProgressState.NO_DATA];
  const known = Object.values(counts).reduce((sum, count) => sum + count, 0);
  return waiting === known
    ? { text: "No data yet", tone: "neutral" }
    : { text: "On track", tone: "good" };
}
