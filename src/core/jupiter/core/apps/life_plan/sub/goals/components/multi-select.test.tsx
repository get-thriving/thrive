import type { EntityId } from "@jupiter/webapi-client";
import { screen } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";

import { GoalMultiSelect } from "#/core/apps/life_plan/sub/goals/components/multi-select";
import { aGoal } from "#/core/apps/life_plan/testing/life-plan";
import { renderWithProviders } from "#/core/testing/render";

const GOALS = [
  aGoal("1", "Run", "2"),
  aGoal("2", "Swim", "2"),
  aGoal("3", "Promotion", "3"),
];

function value(): string {
  return document.querySelector<HTMLInputElement>("input[name='goals']")!.value;
}

describe("GoalMultiSelect", () => {
  it("picks many of an aspect's goals, no more than allowed", async () => {
    const onChange = vi.fn();
    const { user } = renderWithProviders(
      <GoalMultiSelect
        name="goals"
        label="Goals"
        inputsEnabled
        disabled={false}
        onlyForAspect={"2" as EntityId}
        allGoals={GOALS}
        maxSelections={1}
        onChange={onChange}
      />,
    );

    await user.click(await screen.findByRole("combobox", { name: "Goals" }));
    expect(
      screen.getAllByRole("option").map((option) => option.textContent),
    ).toEqual(["Run", "Swim"]);
    await user.click(screen.getByRole("option", { name: "Swim" }));
    expect(value()).toBe("2");
    expect(onChange).toHaveBeenLastCalledWith(["2"]);
    expect(screen.getByRole("option", { name: "Run" })).toHaveAttribute(
      "aria-disabled",
      "true",
    );
  });

  it("follows the goals it is given", async () => {
    renderWithProviders(
      <GoalMultiSelect
        name="goals"
        label="Goals"
        inputsEnabled={false}
        disabled
        allGoals={GOALS}
        value={["3" as EntityId, "99" as EntityId]}
      />,
    );

    expect(
      await screen.findByRole("combobox", { name: "Goals" }),
    ).toBeDisabled();
    expect(value()).toBe("3");
  });
});
