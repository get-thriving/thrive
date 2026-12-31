import { screen } from "@testing-library/react";
import { describe, expect, it } from "vitest";

import { HabitTag } from "#/core/apps/habits/component/habit-tag";
import { aHabit } from "#/core/apps/habits/testing/habit";
import { renderWithProviders } from "#/core/testing/render";

describe("HabitTag", () => {
  it("names the habit", async () => {
    renderWithProviders(<HabitTag habit={aHabit("3", "Stretch")} />);

    expect(await screen.findByText("Stretch")).toBeTruthy();
  });
});
