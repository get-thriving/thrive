import {
  Difficulty,
  Eisen,
  type RecurringTaskDueAtDay,
  RecurringTaskPeriod,
  type RecurringTaskSkipRule,
} from "@jupiter/webapi-client";
import { screen } from "@testing-library/react";
import type { ComponentProps } from "react";
import { describe, expect, it, vi } from "vitest";

import { RecurringTaskGenParamsBlock } from "#/core/common/component/recurring-task-gen-params-block";
import { aFieldError } from "#/core/infra/action-result";
import { renderWithProviders } from "#/core/testing/render";

function input(name: string): HTMLInputElement | null {
  return document.querySelector<HTMLInputElement>(`input[name='${name}']`);
}

function show(
  props: Partial<ComponentProps<typeof RecurringTaskGenParamsBlock>> = {},
) {
  return renderWithProviders(
    <RecurringTaskGenParamsBlock
      inputsEnabled
      period={RecurringTaskPeriod.WEEKLY}
      {...props}
    />,
  );
}

describe("RecurringTaskGenParamsBlock", () => {
  it("asks what a weekly task needs, with what was saved", async () => {
    show({
      eisen: Eisen.URGENT,
      difficulty: Difficulty.HARD,
      actionableFromDay: 2 as RecurringTaskDueAtDay,
      dueAtDay: 5 as RecurringTaskDueAtDay,
    });

    expect(
      await screen.findByRole("button", { name: "Weekly" }),
    ).toHaveAttribute("aria-pressed", "true");
    expect(input("period")!.value).toBe(RecurringTaskPeriod.WEEKLY);
    expect(input("eisen")!.value).toBe(Eisen.URGENT);
    expect(input("difficulty")!.value).toBe(Difficulty.HARD);
    expect(input("actionableFromDay")!.value).toBe("2");
    expect(input("dueAtDay")!.value).toBe("5");
    expect(input("actionableFromMonth")).toBeNull();
    expect(input("skipRule")).toBeNull();
  });

  it("defaults to a regular, easy task", async () => {
    show({ period: RecurringTaskPeriod.DAILY });

    await screen.findByRole("button", { name: "Daily" });
    expect(input("eisen")!.value).toBe(Eisen.REGULAR);
    expect(input("difficulty")!.value).toBe(Difficulty.EASY);
    expect(input("dueAtDay")).toBeNull();
  });

  it.each([
    [RecurringTaskPeriod.MONTHLY, ["actionableFromDay", "dueAtDay"]],
    [
      RecurringTaskPeriod.QUARTERLY,
      ["actionableFromDay", "actionableFromMonth", "dueAtDay", "dueAtMonth"],
    ],
    [
      RecurringTaskPeriod.YEARLY,
      ["actionableFromDay", "actionableFromMonth", "dueAtDay", "dueAtMonth"],
    ],
  ])("asks for the days a %s task is due", async (period, fields) => {
    show({ period });

    await screen.findByText("Period");
    for (const field of [
      "actionableFromDay",
      "actionableFromMonth",
      "dueAtDay",
      "dueAtMonth",
    ]) {
      expect(input(field) !== null).toBe(fields.includes(field));
    }
  });

  it("asks nothing more of no period, and tells of a change", async () => {
    const onChangePeriod = vi.fn();
    const { user } = show({
      allowNonePeriod: true,
      period: "none",
      onChangePeriod,
    });

    await screen.findByRole("button", { name: "None" });
    expect(input("eisen")).toBeNull();
    await user.click(screen.getByRole("button", { name: "Monthly" }));
    expect(onChangePeriod).toHaveBeenCalledWith(RecurringTaskPeriod.MONTHLY);
    expect(input("period")!.value).toBe(RecurringTaskPeriod.MONTHLY);
    expect(input("eisen")).not.toBeNull();
    await user.click(screen.getByRole("button", { name: "None" }));
    expect(input("eisen")).toBeNull();
    expect(input("period")!.value).toBe("none");
    // Picking it again keeps it.
    await user.click(screen.getByRole("button", { name: "None" }));
    expect(input("period")!.value).toBe("none");
  });

  it("tells of a change of difficulty", async () => {
    const onChangeDifficulty = vi.fn();
    const { user } = show({ onChangeDifficulty });

    await user.click(await screen.findByRole("button", { name: "Hard" }));
    expect(onChangeDifficulty).toHaveBeenCalledWith(Difficulty.HARD);
  });

  it("holds the period when it may not change", async () => {
    show({ allowPeriodChange: false });

    expect(await screen.findByRole("button", { name: "Daily" })).toBeDisabled();
    expect(screen.getByRole("button", { name: "Urgent" })).toBeEnabled();
  });

  it("hides the period shown elsewhere, and still posts it", async () => {
    show({ hidePeriod: true, period: RecurringTaskPeriod.WEEKLY });

    expect(await screen.findByRole("button", { name: "Urgent" })).toBeVisible();
    expect(screen.queryByRole("button", { name: "Weekly" })).toBeNull();
    expect(input("period")!.value).toBe(RecurringTaskPeriod.WEEKLY);
  });

  it("names its fields and errors under a prefix, and shows the skip rule", async () => {
    show({
      namePrefix: "catchUp",
      fieldsPrefix: "catch_up",
      allowSkipRule: true,
      skipRule: "even" as RecurringTaskSkipRule,
      actionData: aFieldError("/catch_up_period", "Pick one"),
    });

    expect(await screen.findByText("Pick one")).toBeTruthy();
    expect(input("catchUpPeriod")!.value).toBe(RecurringTaskPeriod.WEEKLY);
    expect(input("catchUpEisen")).not.toBeNull();
    expect(input("catchUpDueAtDay")).not.toBeNull();
    expect(input("catchUpSkipRule")!.value).toBe("even");
  });
});
