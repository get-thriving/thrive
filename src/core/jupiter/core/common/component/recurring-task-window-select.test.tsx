import { RecurringTaskPeriod } from "@jupiter/webapi-client";
import { screen, within } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";

import type { RecurringTaskWindow } from "#/core/common/component/recurring-task-window-select";
import {
  RecurringTaskWindowSelect,
  windowDayChoices,
  windowMonthChoices,
} from "#/core/common/component/recurring-task-window-select";
import { renderWithProviders } from "#/core/testing/render";

const OPEN: RecurringTaskWindow = {
  actionableFromDay: null,
  actionableFromMonth: null,
  dueAtDay: null,
  dueAtMonth: null,
};

function show(
  period: RecurringTaskPeriod,
  value: RecurringTaskWindow = OPEN,
  inputsEnabled = true,
) {
  const onChange = vi.fn();
  const rendered = renderWithProviders(
    <RecurringTaskWindowSelect
      id="window"
      period={period}
      value={value}
      inputsEnabled={inputsEnabled}
      onChange={onChange}
    />,
  );
  return { ...rendered, onChange };
}

describe("windowDayChoices", () => {
  it("has the days of a week, or of a month for the longer periods", () => {
    expect(windowDayChoices(RecurringTaskPeriod.WEEKLY)).toHaveLength(7);
    expect(windowDayChoices(RecurringTaskPeriod.MONTHLY)).toHaveLength(31);
    expect(windowDayChoices(RecurringTaskPeriod.YEARLY)).toHaveLength(31);
  });
});

describe("windowMonthChoices", () => {
  it("has the months of a quarter or a year, and none for shorter periods", () => {
    expect(windowMonthChoices(RecurringTaskPeriod.QUARTERLY)).toEqual([
      { value: 1, text: "Jan/Apr/Jul/Oct" },
      { value: 2, text: "Feb/May/Aug/Nov" },
      { value: 3, text: "Mar/Jun/Sep/Dec" },
    ]);
    expect(windowMonthChoices(RecurringTaskPeriod.YEARLY)).toHaveLength(12);
    expect(windowMonthChoices(RecurringTaskPeriod.MONTHLY)).toEqual([]);
  });
});

describe("RecurringTaskWindowSelect", () => {
  it("asks only for days in a week", () => {
    show(RecurringTaskPeriod.WEEKLY);

    expect(screen.getAllByRole("combobox").map((box) => box.id)).toEqual([
      "window-actionableFromDay",
      "window-dueAtDay",
    ]);
  });

  it("asks for months too in a year", () => {
    show(RecurringTaskPeriod.YEARLY);

    expect(screen.getAllByRole("combobox").map((box) => box.id)).toEqual([
      "window-actionableFromMonth",
      "window-actionableFromDay",
      "window-dueAtMonth",
      "window-dueAtDay",
    ]);
  });

  it("gives the whole window with the one part changed", async () => {
    const { user, onChange } = show(RecurringTaskPeriod.WEEKLY, {
      ...OPEN,
      actionableFromDay: 2,
    });

    await user.click(screen.getByRole("combobox", { name: "Due at day" }));
    await user.click(
      within(screen.getByRole("listbox")).getByRole("option", { name: "5" }),
    );

    expect(onChange).toHaveBeenCalledWith({
      ...OPEN,
      actionableFromDay: 2,
      dueAtDay: 5,
    });
  });

  it("clears a part back to any day", async () => {
    const { user, onChange } = show(RecurringTaskPeriod.WEEKLY, {
      ...OPEN,
      dueAtDay: 4,
    });

    await user.click(screen.getByRole("combobox", { name: "Due at day" }));
    await user.click(
      within(screen.getByRole("listbox")).getByRole("option", { name: "Any" }),
    );

    expect(onChange).toHaveBeenCalledWith(OPEN);
  });

  it("changes nothing when inputs are off", () => {
    show(RecurringTaskPeriod.WEEKLY, OPEN, false);

    for (const box of screen.getAllByRole("combobox")) {
      expect(box).toHaveAttribute("aria-disabled", "true");
    }
  });
});
