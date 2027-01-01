import { screen } from "@testing-library/react";
import { expect, it } from "vitest";

import { InitiativeProgressLegend } from "#/core/apps/initiatives/sub/measure/component/progress-legend";
import { renderWithProviders } from "#/core/testing/render";

it("says what the marks of a bar are", async () => {
  renderWithProviders(<InitiativeProgressLegend />);

  expect(await screen.findByText("where it should be today")).toBeTruthy();
  expect(screen.getByText("a checkpoint")).toBeTruthy();
});
