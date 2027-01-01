import { screen } from "@testing-library/react";
import { expect, it } from "vitest";

import { InitiativeToneChip } from "#/core/apps/initiatives/component/tone-chip";
import { renderWithProviders } from "#/core/testing/render";

it("says its text in its tone", async () => {
  renderWithProviders(<InitiativeToneChip text="2 behind" tone="warning" />);

  expect(await screen.findByText("2 behind")).toHaveAttribute(
    "data-tone",
    "warning",
  );
});
