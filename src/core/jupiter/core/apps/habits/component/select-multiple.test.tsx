import type { EntityId } from "@jupiter/webapi-client";
import { RecurringTaskPeriod } from "@jupiter/webapi-client";
import { screen } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";

import { HabitSelectMultiple } from "#/core/apps/habits/component/select-multiple";
import { aHabit } from "#/core/apps/habits/testing/habit";
import { renderWithProviders } from "#/core/testing/render";

const HABITS = [
  aHabit("3", "Stretch"),
  aHabit("4", "Read"),
  aHabit("5", "Call home", {
    gen_params: {
      ...aHabit("5", "").gen_params,
      period: RecurringTaskPeriod.MONTHLY,
    },
  }),
];

function picked(): string {
  return document.querySelector<HTMLInputElement>("input[name='habits']")!
    .value;
}

describe("HabitSelectMultiple", () => {
  it("adds habits to those picked", async () => {
    const onChange = vi.fn();
    const { user } = renderWithProviders(
      <HabitSelectMultiple
        name="habits"
        label="Habits"
        allHabits={HABITS}
        defaultValue={["3" as EntityId]}
        onChange={onChange}
      />,
    );

    expect(await screen.findByText("Stretch")).toBeTruthy();
    expect(picked()).toBe("3");
    await user.click(screen.getByRole("combobox", { name: "Habits" }));
    await user.click(await screen.findByRole("option", { name: /Call home/u }));

    expect(picked()).toBe("3,5");
    expect(onChange).toHaveBeenCalledWith(["3", "5"]);
  });

  it("offers only the habits of a period, when asked to", async () => {
    const { user } = renderWithProviders(
      <HabitSelectMultiple
        name="habits"
        label="Habits"
        allHabits={HABITS}
        filterPeriod={RecurringTaskPeriod.DAILY}
      />,
    );

    await user.click(await screen.findByRole("combobox", { name: "Habits" }));
    const options = await screen.findAllByRole("option");
    expect(options.map((option) => option.textContent)).toEqual([
      "Stretch Daily",
      "Read Daily",
    ]);
  });

  it("is shut with inputs off", async () => {
    renderWithProviders(
      <HabitSelectMultiple
        name="habits"
        label="Habits"
        allHabits={HABITS}
        inputsEnabled={false}
      />,
    );

    const field = await screen.findByRole("combobox", { name: "Habits" });
    expect((field as HTMLInputElement).disabled).toBe(true);
  });
});
