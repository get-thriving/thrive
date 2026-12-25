import { screen } from "@testing-library/react";
import { describe, expect, it } from "vitest";

import { HabitStackTag } from "#/core/apps/habits/component/habit-stack-tag";
import { aHabitStack } from "#/core/apps/habits/testing/habit";
import { renderWithProviders } from "#/core/testing/render";

describe("HabitStackTag", () => {
  it("names the stack", async () => {
    renderWithProviders(
      <HabitStackTag habitStack={aHabitStack("4", "Morning")} />,
    );

    expect(await screen.findByText("Morning")).toBeTruthy();
  });
});
