import { screen } from "@testing-library/react";
import { describe, expect, it } from "vitest";

import { ChoreStackTag } from "#/core/apps/chores/component/chore-stack-tag";
import { aChoreStack } from "#/core/apps/chores/testing/chore";
import { renderWithProviders } from "#/core/testing/render";

describe("ChoreStackTag", () => {
  it("names the stack", async () => {
    renderWithProviders(
      <ChoreStackTag choreStack={aChoreStack("4", "Morning")} />,
    );

    expect(await screen.findByText("Morning")).toBeTruthy();
  });
});
