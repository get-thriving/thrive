import {
  InitiativeCheckpointState,
  InitiativeProgressState,
} from "@jupiter/webapi-client";
import { expect, it } from "vitest";

import {
  initiativeCheckpointStateName,
  initiativeProgressStateName,
  initiativeProgressStateTone,
} from "#/core/apps/initiatives/sub/measure/progress-state";

it.each([
  [InitiativeProgressState.NOT_STARTED, "Not started", "neutral"],
  [InitiativeProgressState.NO_DATA, "No data yet", "neutral"],
  [InitiativeProgressState.ON_TRACK, "On track", "good"],
  [InitiativeProgressState.BEHIND, "Behind", "warning"],
  [InitiativeProgressState.HOLDING, "Holding", "good"],
  [InitiativeProgressState.REACHED, "Reached", "done"],
  [InitiativeProgressState.MISSED, "Missed", "bad"],
])("says what %s is", (state, name, tone) => {
  expect(initiativeProgressStateName(state)).toBe(name);
  expect(initiativeProgressStateTone(state)).toBe(tone);
});

it("names every state of a checkpoint", () => {
  const names = Object.values(InitiativeCheckpointState).map(
    initiativeCheckpointStateName,
  );
  expect(names.sort()).toEqual([
    "Later",
    "Missed",
    "Next",
    "Reached",
    "Skipped",
  ]);
});
