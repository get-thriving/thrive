import type { EntityId } from "@jupiter/webapi-client";
import { RecurringTaskPeriod } from "@jupiter/webapi-client";
import { screen } from "@testing-library/react";
import { describe, expect, it } from "vitest";

import { KeyHabitsStreaksPropertiesEditor } from "#/core/apps/habits/component/key-habits-streaks-properties-editor";
import { aHabit, aHabitOf } from "#/core/apps/habits/testing/habit";
import { renderWithProviders } from "#/core/testing/render";

const STRETCH = aHabit("3", "Stretch");
const RUN = aHabitOf("4", "Run", RecurringTaskPeriod.WEEKLY);
const READ = aHabit("5", "Read");

function picked(): string {
  return document.querySelector<HTMLInputElement>("input[name='habits']")!
    .value;
}

describe("KeyHabitsStreaksPropertiesEditor", () => {
  it("lists the habits shown, in order, and moves and removes them", async () => {
    const { user } = renderWithProviders(
      <KeyHabitsStreaksPropertiesEditor
        name="habits"
        allHabits={[STRETCH, RUN, READ]}
        defaultValue={["4", "3"] as EntityId[]}
        inputsEnabled
      />,
    );

    expect(
      await screen.findByRole("button", { name: "Remove Run" }),
    ).toBeTruthy();
    expect(picked()).toBe("4,3");
    await user.click(screen.getByRole("button", { name: "Move Stretch up" }));
    expect(picked()).toBe("3,4");
    await user.click(screen.getByRole("button", { name: "Remove Run" }));
    expect(picked()).toBe("3");
  });

  it("adds a habit at the end", async () => {
    const { user } = renderWithProviders(
      <KeyHabitsStreaksPropertiesEditor
        name="habits"
        allHabits={[STRETCH, RUN, READ]}
        defaultValue={["3"] as EntityId[]}
        inputsEnabled
      />,
    );

    await user.click(
      await screen.findByRole("combobox", { name: "Habits to show" }),
    );
    await user.click(await screen.findByRole("option", { name: /Read/u }));

    expect(picked()).toBe("3,5");
  });

  it("says how many habits it showed are gone", async () => {
    const { unmount } = renderWithProviders(
      <KeyHabitsStreaksPropertiesEditor
        name="habits"
        allHabits={[STRETCH]}
        defaultValue={["3", "8"] as EntityId[]}
        inputsEnabled
      />,
    );

    expect(
      await screen.findByText(/A habit this widget showed is archived/u),
    ).toBeTruthy();
    expect(picked()).toBe("3");
    unmount();

    renderWithProviders(
      <KeyHabitsStreaksPropertiesEditor
        name="habits"
        allHabits={[STRETCH]}
        defaultValue={["3", "8", "9"] as EntityId[]}
        inputsEnabled
      />,
    );
    expect(
      await screen.findByText(/2 habits this widget showed are archived/u),
    ).toBeTruthy();
  });

  it("says when no habit is chosen", async () => {
    renderWithProviders(
      <KeyHabitsStreaksPropertiesEditor
        name="habits"
        allHabits={[STRETCH]}
        defaultValue={[]}
        inputsEnabled
      />,
    );

    expect(await screen.findByText(/No habits chosen yet/u)).toBeTruthy();
  });
});
