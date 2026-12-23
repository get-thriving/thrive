import { screen } from "@testing-library/react";
import { describe, expect, it } from "vitest";

import { ChoreTag } from "#/core/apps/chores/component/tag";
import { aChore } from "#/core/apps/chores/testing/chore";
import { renderWithProviders } from "#/core/testing/render";

describe("ChoreTag", () => {
  it("names the chore", async () => {
    renderWithProviders(<ChoreTag chore={aChore("3", "Water the plants")} />);

    expect(await screen.findByText("Water the plants")).toBeTruthy();
  });
});
