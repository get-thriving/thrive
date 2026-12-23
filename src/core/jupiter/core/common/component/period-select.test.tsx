import { RecurringTaskPeriod } from "@jupiter/webapi-client";
import { screen, within } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";

import { PeriodSelect } from "#/core/common/component/period-select";
import { renderWithProviders } from "#/core/testing/render";

function sent(): string {
  return document.querySelector<HTMLInputElement>("input[name='period']")!
    .value;
}

describe("PeriodSelect", () => {
  it("picks one period, daily to start with", async () => {
    const onChange = vi.fn();
    const { user } = renderWithProviders(
      <PeriodSelect
        labelId="period"
        label="Period"
        name="period"
        inputsEnabled
        onChange={onChange}
      />,
    );

    expect(sent()).toBe(RecurringTaskPeriod.DAILY);
    await user.click(await screen.findByRole("button", { name: "Weekly" }));
    expect(sent()).toBe(RecurringTaskPeriod.WEEKLY);
    expect(onChange).toHaveBeenCalledWith(RecurringTaskPeriod.WEEKLY);
    // Picking it again keeps it.
    await user.click(screen.getByRole("button", { name: "Weekly" }));
    expect(sent()).toBe(RecurringTaskPeriod.WEEKLY);
  });

  it("can be none, and offers only the periods allowed", async () => {
    const { user } = renderWithProviders(
      <PeriodSelect
        labelId="period"
        label="Period"
        name="period"
        inputsEnabled
        allowNonePeriod
        defaultValue={RecurringTaskPeriod.MONTHLY}
        allowedValues={[
          RecurringTaskPeriod.MONTHLY,
          RecurringTaskPeriod.YEARLY,
        ]}
      />,
    );

    expect(await screen.findByRole("button", { name: "Monthly" })).toBeTruthy();
    expect(screen.queryByRole("button", { name: "Daily" })).toBeNull();
    await user.click(screen.getByRole("button", { name: "None" }));
    expect(sent()).toBe("none");
  });

  it("picks several, sent in the order of the periods", async () => {
    const { user } = renderWithProviders(
      <PeriodSelect
        labelId="period"
        label="Period"
        name="period"
        inputsEnabled
        multiSelect
        defaultValue={[RecurringTaskPeriod.YEARLY]}
      />,
    );

    await user.click(await screen.findByRole("button", { name: "Daily" }));
    expect(sent()).toBe("daily,yearly");
  });

  it("follows the value it is given", async () => {
    const { rerender } = renderWithProviders(
      <PeriodSelect
        labelId="period"
        label="Period"
        name="period"
        inputsEnabled={false}
        value={RecurringTaskPeriod.QUARTERLY}
      />,
    );

    expect(
      await screen.findByRole("button", { name: "Quarterly" }),
    ).toHaveAttribute("aria-pressed", "true");
    expect(screen.getByRole("button", { name: "Daily" })).toBeDisabled();
    expect(sent()).toBe(RecurringTaskPeriod.QUARTERLY);
    void rerender;
  });

  it("is a drop-down when compact", async () => {
    const onChange = vi.fn();
    const { user } = renderWithProviders(
      <PeriodSelect
        labelId="period"
        label="Period"
        name="period"
        inputsEnabled
        compact
        allowNonePeriod
        defaultValue="none"
        onChange={onChange}
      />,
    );

    const select = await screen.findByRole("combobox", { name: "Period" });
    expect(select.textContent).toBe("None");
    await user.click(select);
    await user.click(
      within(screen.getByRole("listbox")).getByRole("option", {
        name: "Monthly",
      }),
    );
    expect(onChange).toHaveBeenCalledWith(RecurringTaskPeriod.MONTHLY);
    expect(sent()).toBe(RecurringTaskPeriod.MONTHLY);
  });

  it("is a drop-down of several when compact", async () => {
    const { user } = renderWithProviders(
      <PeriodSelect
        labelId="period"
        label="Period"
        name="period"
        inputsEnabled
        compact
        multiSelect
        defaultValue={[RecurringTaskPeriod.WEEKLY]}
      />,
    );

    const select = await screen.findByRole("combobox", { name: "Period" });
    await user.click(select);
    await user.click(screen.getByRole("option", { name: "Daily" }));
    expect(sent()).toBe("daily,weekly");
    expect(select.textContent).toBe("Weekly, Daily");
  });
});
