import { expect, it } from "vitest";

import { initiativeHoldStep } from "#/core/apps/initiatives/sub/measure/hold-step";
import {
  aGymEntry,
  aWeightEntry,
} from "#/core/apps/initiatives/testing/initiative";

const YEAR = { start: "2026-01-01", end: "2026-12-31" };

it("comes after the last checkpoint", () => {
  expect(initiativeHoldStep(aWeightEntry(), YEAR)).toEqual({
    until: "2026-12-01",
    isHolding: false,
    text: "Starts at 85",
  });
});

it("ends sooner when the value was reached sooner", () => {
  const entry = aWeightEntry({ progress: { holding_until: "2026-10-05" } });
  expect(initiativeHoldStep(entry, YEAR)).toEqual({
    until: "2026-10-05",
    isHolding: true,
    text: "Holding now",
  });
});

it("is not there when nothing is to be held", () => {
  const entry = aWeightEntry();
  const target = { ...entry.measure.target, hold_for_months: null } as never;
  expect(
    initiativeHoldStep(aWeightEntry({ measure: { target } }), YEAR),
  ).toBeNull();
  expect(initiativeHoldStep(aGymEntry(), YEAR)).toBeNull();
});
