import { InitiativeTargetSide } from "@jupiter/webapi-client";
import { expect, it } from "vitest";

import { checkpointMarks } from "#/core/apps/initiatives/sub/measure/checkpoint-marks";
import {
  aCheckEntry,
  aGymEntry,
  aMealsEntry,
  aPlaysEntry,
  aWeightEntry,
} from "#/core/apps/initiatives/testing/initiative";

it("has those of a metric between what it starts from and the last", () => {
  expect(checkpointMarks(aWeightEntry())).toEqual([50]);
});

it("has none of a metric without an entry, or already there", () => {
  for (const startValue of [null, undefined, 85]) {
    expect(
      checkpointMarks(aWeightEntry({ progress: { start_value: startValue } })),
    ).toEqual([]);
  }
  expect(checkpointMarks({ ...aWeightEntry(), progress: null })).toEqual([]);
});

it("leaves out those behind where a metric starts from", () => {
  const target = {
    kind: "metric",
    side: InitiativeTargetSide.AT_MOST,
    checkpoints: [{ value: 97 }, { value: 90 }, { value: 85 }],
  } as never;
  expect(checkpointMarks(aWeightEntry({ measure: { target } }))).toEqual([50]);
});

it("has those of a list and of a number of times from nothing", () => {
  expect(checkpointMarks(aPlaysEntry())).toEqual([50]);
  const target = {
    kind: "times",
    checkpoints: [{ value: 10 }, { value: 40 }],
  } as never;
  expect(checkpointMarks(aMealsEntry({ measure: { target } }))).toEqual([25]);
});

it("has none of a share or a big plan", () => {
  expect(checkpointMarks(aGymEntry())).toEqual([]);
  expect(checkpointMarks(aCheckEntry())).toEqual([]);
});
