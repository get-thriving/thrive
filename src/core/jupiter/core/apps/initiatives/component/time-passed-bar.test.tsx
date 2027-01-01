import { screen } from "@testing-library/react";
import { expect, it } from "vitest";

import { InitiativeTimePassedBar } from "#/core/apps/initiatives/component/time-passed-bar";
import { TODAY } from "#/core/apps/initiatives/testing/initiative";
import { renderWithProviders } from "#/core/testing/render";

it("says how long it has been, and has left", async () => {
  renderWithProviders(
    <InitiativeTimePassedBar
      initiative={{ start_date: "2026-01", end_date: "2026-12" }}
      today={TODAY}
    />,
  );

  expect(await screen.findByText("24 weeks in")).toBeTruthy();
  expect(screen.getByText("29 weeks left")).toBeTruthy();
});
