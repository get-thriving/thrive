import type { EntityId } from "@jupiter/webapi-client";
import { RecurringTaskPeriod } from "@jupiter/webapi-client";
import { screen } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";

import { ChoreSelectMultiple } from "#/core/apps/chores/component/select-multiple";
import { aChore } from "#/core/apps/chores/testing/chore";
import { renderWithProviders } from "#/core/testing/render";

const CHORES = [
  aChore("3", "Water the plants"),
  aChore("4", "Sweep the porch"),
  aChore("5", "Clean the gutters", {
    gen_params: {
      ...aChore("5", "").gen_params,
      period: RecurringTaskPeriod.MONTHLY,
    },
  }),
];

function picked(): string {
  return document.querySelector<HTMLInputElement>("input[name='chores']")!
    .value;
}

describe("ChoreSelectMultiple", () => {
  it("adds chores to those picked", async () => {
    const onChange = vi.fn();
    const { user } = renderWithProviders(
      <ChoreSelectMultiple
        name="chores"
        label="Chores"
        allChores={CHORES}
        defaultValue={["3" as EntityId]}
        onChange={onChange}
      />,
    );

    expect(await screen.findByText("Water the plants")).toBeTruthy();
    expect(picked()).toBe("3");
    await user.click(screen.getByRole("combobox", { name: "Chores" }));
    await user.click(
      await screen.findByRole("option", { name: /Clean the gutters/u }),
    );

    expect(picked()).toBe("3,5");
    expect(onChange).toHaveBeenCalledWith(["3", "5"]);
  });

  it("offers only the chores of a period, when asked to", async () => {
    const { user } = renderWithProviders(
      <ChoreSelectMultiple
        name="chores"
        label="Chores"
        allChores={CHORES}
        filterPeriod={RecurringTaskPeriod.DAILY}
      />,
    );

    await user.click(await screen.findByRole("combobox", { name: "Chores" }));
    const options = await screen.findAllByRole("option");
    expect(options.map((option) => option.textContent)).toEqual([
      "Water the plants Daily",
      "Sweep the porch Daily",
    ]);
  });

  it("is shut with inputs off", async () => {
    renderWithProviders(
      <ChoreSelectMultiple
        name="chores"
        label="Chores"
        allChores={CHORES}
        inputsEnabled={false}
      />,
    );

    const field = await screen.findByRole("combobox", { name: "Chores" });
    expect((field as HTMLInputElement).disabled).toBe(true);
  });
});
