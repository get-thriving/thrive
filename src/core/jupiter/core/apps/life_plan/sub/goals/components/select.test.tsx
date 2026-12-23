import type { EntityId } from "@jupiter/webapi-client";
import { screen } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";

import { GoalSelect } from "#/core/apps/life_plan/sub/goals/components/select";
import { aGoal } from "#/core/apps/life_plan/testing/life-plan";
import { renderWithProviders } from "#/core/testing/render";

// Health: Run > Run 10k; Work: Promotion.
const GOALS = [
  aGoal("1", "Run", "2"),
  aGoal("2", "Run 10k", "2", "1"),
  aGoal("3", "Promotion", "3"),
];

function value(): string {
  return document.querySelector<HTMLInputElement>("input[name='goal']")!.value;
}

describe("GoalSelect", () => {
  it("lists the goals of an aspect, each under its parent", async () => {
    const { user } = renderWithProviders(
      <GoalSelect
        name="goal"
        label="Goal"
        inputsEnabled
        disabled={false}
        onlyForAspect={"2" as EntityId}
        allGoals={GOALS}
      />,
    );

    const field = await screen.findByRole("combobox", { name: "Goal" });
    expect(value()).toBe("");
    await user.click(field);
    expect(
      screen.getAllByRole("option").map((option) => option.textContent),
    ).toEqual([" Run", "- Run 10k"]);
  });

  it("sends the goal picked, over the one it started with", async () => {
    const onChange = vi.fn();
    const { user } = renderWithProviders(
      <GoalSelect
        name="goal"
        label="Goal"
        inputsEnabled
        disabled={false}
        allGoals={GOALS}
        defaultValue={null}
        onChange={onChange}
      />,
    );

    const field = await screen.findByRole("combobox", { name: "Goal" });
    await user.click(field);
    await user.click(screen.getByRole("option", { name: "- Run 10k" }));
    expect(field).toHaveValue("Run 10k");
    expect(value()).toBe("2");
    expect(onChange).toHaveBeenCalledWith("2");
  });

  it("clears the goal", async () => {
    const onChange = vi.fn();
    const { user } = renderWithProviders(
      <GoalSelect
        name="goal"
        label="Goal"
        inputsEnabled
        disabled={false}
        allGoals={GOALS}
        defaultValue={"3" as EntityId}
        onChange={onChange}
      />,
    );

    const field = await screen.findByRole("combobox", { name: "Goal" });
    expect(field).toHaveValue("Promotion");
    expect(value()).toBe("3");
    await user.click(field);
    await user.click(screen.getByRole("button", { name: "Clear" }));
    expect(value()).toBe("");
    expect(onChange).toHaveBeenCalledWith(null);
  });

  it("is off when the aspect has no goals", async () => {
    renderWithProviders(
      <GoalSelect
        name="goal"
        label="Goal"
        inputsEnabled
        disabled={false}
        onlyForAspect={"9" as EntityId}
        allGoals={GOALS}
        value={null}
      />,
    );

    expect(
      await screen.findByRole("combobox", { name: "Goal" }),
    ).toBeDisabled();
  });
});

describe("GoalSelect with a goal it does not know", () => {
  it("sends that goal until another is picked", async () => {
    const { user } = renderWithProviders(
      <GoalSelect
        name="goal"
        label="Goal"
        inputsEnabled
        disabled={false}
        allGoals={GOALS}
        defaultValue={"99" as EntityId}
      />,
    );

    const field = await screen.findByRole("combobox", { name: "Goal" });
    expect(value()).toBe("99");
    await user.click(field);
    await user.click(screen.getByRole("option", { name: "Promotion" }));
    expect(value()).toBe("3");
  });
});
