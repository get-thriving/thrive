import { InitiativeProgressState } from "@jupiter/webapi-client";
import { screen } from "@testing-library/react";
import { expect, it } from "vitest";

import { InitiativeSummaryBar } from "#/core/apps/initiatives/component/summary";
import {
  TODAY,
  aGymEntry,
  aMealsEntry,
  aWeightEntry,
  anInitiative,
} from "#/core/apps/initiatives/testing/initiative";
import { renderWithProviders } from "#/core/testing/render";

it("counts the targets in each state, but for those with nothing to say", async () => {
  const noData = { progress: { state: InitiativeProgressState.NO_DATA } };
  const behind = { progress: { state: InitiativeProgressState.BEHIND } };
  renderWithProviders(
    <InitiativeSummaryBar
      initiative={anInitiative("1", "Health")}
      measures={[
        aWeightEntry(),
        aGymEntry(),
        aMealsEntry(behind),
        aMealsEntry(noData),
      ]}
      today={TODAY}
    />,
  );

  expect(await screen.findByText("2 on track")).toBeTruthy();
  expect(
    [...document.querySelectorAll("[data-tone]")].map((it) => it.textContent),
  ).toEqual(["2 on track", "1 behind"]);
});
