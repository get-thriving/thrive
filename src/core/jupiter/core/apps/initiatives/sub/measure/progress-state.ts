import {
  InitiativeCheckpointState,
  InitiativeProgressState,
} from "@jupiter/webapi-client";

import type { InitiativeTone } from "#/core/apps/initiatives/standing";

export function initiativeProgressStateName(
  state: InitiativeProgressState,
): string {
  switch (state) {
    case InitiativeProgressState.NOT_STARTED:
      return "Not started";
    case InitiativeProgressState.NO_DATA:
      return "No data yet";
    case InitiativeProgressState.ON_TRACK:
      return "On track";
    case InitiativeProgressState.BEHIND:
      return "Behind";
    case InitiativeProgressState.HOLDING:
      return "Holding";
    case InitiativeProgressState.REACHED:
      return "Reached";
    case InitiativeProgressState.MISSED:
      return "Missed";
  }
}

export function initiativeProgressStateTone(
  state: InitiativeProgressState,
): InitiativeTone {
  switch (state) {
    case InitiativeProgressState.NOT_STARTED:
    case InitiativeProgressState.NO_DATA:
      return "neutral";
    case InitiativeProgressState.ON_TRACK:
    case InitiativeProgressState.HOLDING:
      return "good";
    case InitiativeProgressState.BEHIND:
      return "warning";
    case InitiativeProgressState.REACHED:
      return "done";
    case InitiativeProgressState.MISSED:
      return "bad";
  }
}

export function initiativeCheckpointStateName(
  state: InitiativeCheckpointState,
): string {
  switch (state) {
    case InitiativeCheckpointState.REACHED:
      return "Reached";
    case InitiativeCheckpointState.MISSED:
      return "Missed";
    case InitiativeCheckpointState.SKIPPED:
      return "Skipped";
    case InitiativeCheckpointState.NEXT:
      return "Next";
    case InitiativeCheckpointState.LATER:
      return "Later";
  }
}
