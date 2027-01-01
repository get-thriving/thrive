import { InitiativeProgressState } from "@jupiter/webapi-client";
import { screen } from "@testing-library/react";
import { expect, it } from "vitest";

import { InitiativeStateBlocks } from "#/core/apps/initiatives/component/state-blocks";
import {
  aGymEntry,
  aMealsEntry,
  aWeightEntry,
} from "#/core/apps/initiatives/testing/initiative";
import { renderWithProviders } from "#/core/testing/render";

it("has a block for each, and says how each is going", async () => {
  renderWithProviders(
    <InitiativeStateBlocks
      label="Efforts"
      entries={[
        aGymEntry(),
        aMealsEntry({ progress: { state: InitiativeProgressState.BEHIND } }),
        { ...aWeightEntry(), metric: null, progress: null },
      ]}
    />,
  );

  const blocks = await screen.findByRole("img", {
    name: "Efforts: on track, behind, not visible",
  });
  expect(blocks.children).toHaveLength(3);
});
