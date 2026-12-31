import type { AspectSummary, EntityId } from "@jupiter/webapi-client";
import { RecurringTaskPeriod } from "@jupiter/webapi-client";
import { screen } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";

import { HabitSelectSingle } from "#/core/apps/habits/component/select-single";
import { aHabitOf, aHabitSummary } from "#/core/apps/habits/testing/habit";
import { anAspect } from "#/core/apps/life_plan/testing/life-plan";
import { renderWithProviders } from "#/core/testing/render";

const { DAILY, WEEKLY } = RecurringTaskPeriod;

const ASPECTS = [
  anAspect("1", "Life", null, ["2", "3"]),
  anAspect("2", "Health", "1"),
  anAspect("3", "Work", "1"),
] as AspectSummary[];

const HABITS = [
  aHabitSummary(
    aHabitOf("7", "Plan the week", WEEKLY, { aspect_ref_id: "3" as EntityId }),
  ),
  aHabitSummary(
    aHabitOf("5", "Run", WEEKLY, { aspect_ref_id: "2" as EntityId }),
  ),
  aHabitSummary(
    aHabitOf("6", "Stretch", DAILY, { aspect_ref_id: "2" as EntityId }),
  ),
];

function picked(): string {
  return document.querySelector<HTMLInputElement>("input[name='habit']")!.value;
}

describe("HabitSelectSingle", () => {
  it("offers the habits by period, and picks one", async () => {
    const onChange = vi.fn();
    const { user } = renderWithProviders(
      <HabitSelectSingle
        name="habit"
        label="Habit"
        allHabits={HABITS}
        defaultValue={"5" as EntityId}
        onChange={onChange}
      />,
    );

    const field = await screen.findByRole("combobox", { name: "Habit" });
    expect((field as HTMLInputElement).value).toBe("Run");
    await user.click(field);
    expect(
      (await screen.findAllByRole("option")).map(
        (option) => option.textContent,
      ),
    ).toEqual(["Stretch Daily", "Plan the week Weekly", "Run Weekly"]);
    await user.click(screen.getByRole("option", { name: /Stretch/u }));

    expect(picked()).toBe("6");
    expect(onChange).toHaveBeenCalledWith("6");
  });

  it("groups the habits under their aspects", async () => {
    const { user } = renderWithProviders(
      <HabitSelectSingle
        name="habit"
        label="Habit"
        allHabits={HABITS}
        groupByAspects
        allAspects={ASPECTS}
      />,
    );

    await user.click(await screen.findByRole("combobox", { name: "Habit" }));

    expect(await screen.findByText("Life / Health")).toBeTruthy();
    expect(screen.getByText("Life / Work")).toBeTruthy();
    expect(
      screen.getAllByRole("option").map((option) => option.textContent),
    ).toEqual(["Stretch Daily", "Run Weekly", "Plan the week Weekly"]);
  });

  it("clears the habit only when none is allowed", async () => {
    const { user } = renderWithProviders(
      <HabitSelectSingle
        name="habit"
        label="Habit"
        allowNone
        allHabits={HABITS}
        defaultValue={"5" as EntityId}
      />,
    );

    await user.click(await screen.findByRole("combobox", { name: "Habit" }));
    await user.click(screen.getByRole("button", { name: "Clear" }));

    expect(picked()).toBe("");
  });
});
