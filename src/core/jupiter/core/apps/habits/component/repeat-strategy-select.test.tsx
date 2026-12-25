import { HabitRepeatsStrategy } from "@jupiter/webapi-client";
import { screen } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";

import { HabitRepeatStrategySelect } from "#/core/apps/habits/component/repeat-strategy-select";
import { strategyName } from "#/core/apps/habits/repeats-strategy";
import { renderWithProviders } from "#/core/testing/render";

function picked(): string {
  return document.querySelector<HTMLInputElement>("input[name='strategy']")!
    .value;
}

describe("HabitRepeatStrategySelect", () => {
  it("starts at none, when none is allowed, and picks a strategy", async () => {
    const onChange = vi.fn();
    const { user } = renderWithProviders(
      <HabitRepeatStrategySelect
        name="strategy"
        inputsEnabled
        allowNone
        onChange={onChange}
      />,
    );

    expect(await screen.findByRole("button", { name: "None" })).toHaveAttribute(
      "aria-pressed",
      "true",
    );
    expect(picked()).toBe("none");
    const name = strategyName(HabitRepeatsStrategy.SPREAD_OUT_NO_OVERLAP);
    await user.click(screen.getByRole("button", { name }));

    expect(picked()).toBe(HabitRepeatsStrategy.SPREAD_OUT_NO_OVERLAP);
    expect(onChange).toHaveBeenCalledWith(
      HabitRepeatsStrategy.SPREAD_OUT_NO_OVERLAP,
    );
  });

  it("keeps a strategy when it is clicked again", async () => {
    const { user } = renderWithProviders(
      <HabitRepeatStrategySelect
        name="strategy"
        inputsEnabled
        defaultValue={HabitRepeatsStrategy.ALL_SAME}
      />,
    );

    const allSame = await screen.findByRole("button", {
      name: strategyName(HabitRepeatsStrategy.ALL_SAME),
    });
    await user.click(allSame);

    expect(picked()).toBe(HabitRepeatsStrategy.ALL_SAME);
    expect(screen.queryByRole("button", { name: "None" })).toBeNull();
  });

  it("follows the value it is given, and is shut with inputs off", async () => {
    renderWithProviders(
      <HabitRepeatStrategySelect
        name="strategy"
        inputsEnabled={false}
        value={HabitRepeatsStrategy.ALL_SAME}
      />,
    );

    const allSame = await screen.findByRole("button", {
      name: strategyName(HabitRepeatsStrategy.ALL_SAME),
    });
    expect(allSame).toHaveAttribute("aria-pressed", "true");
    expect(allSame).toBeDisabled();
  });
});
