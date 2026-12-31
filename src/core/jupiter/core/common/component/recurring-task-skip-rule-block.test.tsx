import {
  RecurringTaskPeriod,
  type RecurringTaskSkipRule,
} from "@jupiter/webapi-client";
import { screen } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";

import { RecurringTaskSkipRuleBlock } from "#/core/common/component/recurring-task-skip-rule-block";
import { renderWithProviders } from "#/core/testing/render";

function rule(): string {
  return document.querySelector<HTMLInputElement>("input[name='skipRule']")!
    .value;
}

function show(
  period: RecurringTaskPeriod,
  skipRule?: string,
  inputsEnabled = true,
) {
  return renderWithProviders(
    <RecurringTaskSkipRuleBlock
      inputsEnabled={inputsEnabled}
      name="skipRule"
      period={period}
      skipRule={skipRule as RecurringTaskSkipRule | undefined}
    />,
  );
}

function kinds(): string[] {
  return screen
    .getAllByRole("button")
    .map((button) => button.textContent ?? "");
}

describe("RecurringTaskSkipRuleBlock", () => {
  it.each([
    [
      RecurringTaskPeriod.DAILY,
      ["None", "Even", "Odd", "Every", "In Week", "In Month"],
    ],
    [RecurringTaskPeriod.WEEKLY, ["None", "Even", "Odd", "Every", "In Year"]],
    [RecurringTaskPeriod.MONTHLY, ["None", "Even", "Odd", "Every", "Custom"]],
    [RecurringTaskPeriod.QUARTERLY, ["None", "Even", "Odd", "Every", "Custom"]],
    [RecurringTaskPeriod.YEARLY, ["None", "Even", "Odd", "Every"]],
  ])("offers the rules that fit a %s period", async (period, expected) => {
    show(period);

    await screen.findByText("Skip Rule");
    expect(kinds()).toEqual(expected);
    expect(screen.getByRole("button", { name: "None" })).toHaveAttribute(
      "aria-pressed",
      "true",
    );
    expect(rule()).toBe("");
  });

  it("skips every other period, or every n shifted by k", async () => {
    const { user } = show(RecurringTaskPeriod.DAILY);

    await user.click(await screen.findByRole("button", { name: "Odd" }));
    expect(rule()).toBe("odd");
    await user.click(screen.getByRole("button", { name: "Every" }));
    expect(rule()).toBe("every 3 0");
    const [n, k] = screen.getAllByRole("textbox");
    await user.clear(n);
    await user.type(n, "5");
    await user.clear(k);
    await user.type(k, "2");
    expect(rule()).toBe("every 5 2");
    // What is not a number cannot be saved as one.
    await user.clear(n);
    expect(rule()).toBe("every -1 -1");
  });

  it("skips the days of the week picked", async () => {
    const { user } = show(RecurringTaskPeriod.DAILY);

    await user.click(await screen.findByRole("button", { name: "In Week" }));
    expect(rule()).toBe("custom_daily_rel_weekly 1");
    await user.click(screen.getByRole("checkbox", { name: "Wed" }));
    await user.click(screen.getByRole("checkbox", { name: "Mon" }));
    expect(rule()).toBe("custom_daily_rel_weekly 3");
  });

  it.each([
    [
      RecurringTaskPeriod.DAILY,
      "In Month",
      "31",
      "custom_daily_rel_monthly 1 31",
    ],
    [
      RecurringTaskPeriod.WEEKLY,
      "In Year",
      "52",
      "custom_weekly_rel_yearly 1 52",
    ],
    [
      RecurringTaskPeriod.MONTHLY,
      "Custom",
      "Dec",
      "custom_monthly_rel_yearly 1 12",
    ],
    [
      RecurringTaskPeriod.QUARTERLY,
      "Custom",
      "Q4",
      "custom_quarterly_rel_yearly 1 4",
    ],
  ])(
    "skips the parts of a %s period picked",
    async (period, kind, part, expected) => {
      const { user } = show(period);

      await user.click(await screen.findByRole("button", { name: kind }));
      await user.click(screen.getByRole("checkbox", { name: part }));
      expect(rule()).toBe(expected);
    },
  );

  it("starts from the rule saved, unless it does not fit the period", async () => {
    const { unmount } = show(
      RecurringTaskPeriod.DAILY,
      "custom_daily_rel_weekly 2 4",
    );
    expect(await screen.findByRole("checkbox", { name: "Tue" })).toBeChecked();
    expect(screen.getByRole("checkbox", { name: "Thu" })).toBeChecked();
    expect(screen.getByRole("checkbox", { name: "Mon" })).not.toBeChecked();
    unmount();

    show(RecurringTaskPeriod.WEEKLY, "custom_daily_rel_weekly 2 4");
    expect(await screen.findByRole("button", { name: "None" })).toHaveAttribute(
      "aria-pressed",
      "true",
    );
    expect(rule()).toBe("");
  });

  it("changes nothing when inputs are off", async () => {
    show(RecurringTaskPeriod.DAILY, "custom_daily_rel_weekly 1", false);

    expect(await screen.findByRole("button", { name: "Even" })).toBeDisabled();
    expect(screen.getByRole("checkbox", { name: "Mon" })).toBeDisabled();
  });

  it("says each change made, and which were typed", async () => {
    const onChange = vi.fn();
    const { user } = renderWithProviders(
      <RecurringTaskSkipRuleBlock
        inputsEnabled
        hideLabel
        name="skipRule"
        period={RecurringTaskPeriod.DAILY}
        onChange={onChange}
      />,
    );

    await user.click(await screen.findByRole("button", { name: "Every" }));
    expect(onChange).toHaveBeenLastCalledWith("every 3 0", false);
    const [n] = screen.getAllByRole("textbox");
    await user.type(n, "1");
    expect(onChange).toHaveBeenLastCalledWith("every 31 0", true);
    expect(screen.queryByText("Skip Rule")).toBeNull();
  });
});
