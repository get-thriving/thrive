import { RecurringTaskPeriod } from "@jupiter/webapi-client";
import { screen } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";

import { HabitStackSelectSingle } from "#/core/apps/habits/component/stack-select-single";
import { aHabitStack } from "#/core/apps/habits/testing/habit";
import { renderWithProviders } from "#/core/testing/render";

const STACKS = [
  aHabitStack("4", "Morning"),
  aHabitStack("5", "Evening", RecurringTaskPeriod.WEEKLY),
];

function picked(): string {
  return document.querySelector<HTMLInputElement>("input[name='stack']")!.value;
}

describe("HabitStackSelectSingle", () => {
  it("picks a stack, and says so", async () => {
    const onChange = vi.fn();
    const { user } = renderWithProviders(
      <HabitStackSelectSingle
        name="stack"
        label="Stack"
        allStacks={STACKS}
        defaultValue={"4" as never}
        onChange={onChange}
      />,
    );

    const field = await screen.findByRole("combobox", { name: "Stack" });
    expect((field as HTMLInputElement).value).toBe("Morning");
    expect(picked()).toBe("4");
    await user.click(field);
    await user.click(await screen.findByRole("option", { name: /Evening/u }));

    expect(picked()).toBe("5");
    expect(onChange).toHaveBeenCalledWith("5");
  });

  it("clears the stack when none is allowed", async () => {
    const onChange = vi.fn();
    const { user } = renderWithProviders(
      <HabitStackSelectSingle
        name="stack"
        label="Stack"
        allowNone
        allStacks={STACKS}
        defaultValue={"4" as never}
        onChange={onChange}
      />,
    );

    await user.click(await screen.findByRole("combobox", { name: "Stack" }));
    await user.click(screen.getByRole("button", { name: "Clear" }));

    expect(picked()).toBe("");
    expect(onChange).toHaveBeenCalledWith(undefined);
  });

  it("starts with no stack, and is shut with inputs off", async () => {
    renderWithProviders(
      <HabitStackSelectSingle
        name="stack"
        label="Stack"
        allStacks={STACKS}
        inputsEnabled={false}
      />,
    );

    const field = await screen.findByRole("combobox", { name: "Stack" });
    expect((field as HTMLInputElement).disabled).toBe(true);
    expect(picked()).toBe("");
  });
});
