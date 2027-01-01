import { screen } from "@testing-library/react";
import { expect, it } from "vitest";

import { InitiativeProgressBar } from "#/core/apps/initiatives/sub/measure/component/progress-bar";
import {
  aGymEntry,
  aWeightEntry,
} from "#/core/apps/initiatives/testing/initiative";
import { renderWithProviders } from "#/core/testing/render";

const marks = () => document.querySelectorAll("[data-checkpoint-mark]");
const tick = () => document.querySelector("[data-expected-tick]");

it("says how far it is, should be, and where the checkpoints are", async () => {
  renderWithProviders(
    <InitiativeProgressBar
      entry={aWeightEntry({ progress: { percent: 69.6 } })}
      label="Weight"
    />,
  );

  expect(
    await screen.findByRole("progressbar", { name: "Weight" }),
  ).toHaveAttribute("aria-valuenow", "70");
  expect(tick()).toBeTruthy();
  expect(marks()).toHaveLength(1);
});

it("has no tick for what has nothing to be at", async () => {
  renderWithProviders(
    <InitiativeProgressBar
      entry={aGymEntry({ progress: { expected_percent: null } })}
      label="Gym"
    />,
  );

  await screen.findByRole("progressbar");
  expect(tick()).toBeNull();
  expect(marks()).toHaveLength(0);
});

it("is empty for what can't be seen", async () => {
  renderWithProviders(
    <InitiativeProgressBar
      entry={{ ...aGymEntry(), progress: null }}
      label="Gym"
    />,
  );

  expect(await screen.findByRole("progressbar")).toHaveAttribute(
    "aria-valuenow",
    "0",
  );
  expect(tick()).toBeNull();
});
