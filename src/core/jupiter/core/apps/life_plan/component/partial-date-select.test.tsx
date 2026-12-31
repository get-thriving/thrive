import type { PartialDate } from "@jupiter/webapi-client";
import { screen } from "@testing-library/react";
import { describe, expect, it } from "vitest";

import { PartialDateSelect } from "#/core/apps/life_plan/component/partial-date-select";
import { aMilestone } from "#/core/apps/life_plan/testing/life-plan";
import { renderWithProviders } from "#/core/testing/render";

const MILESTONES = [aMilestone("7", "Wedding", "1", "2024-09-01")];

function value(): string {
  return document.querySelector<HTMLInputElement>("input[name='start']")!.value;
}

function show(
  initialDate?: string,
  inputsEnabled = true,
  onChange?: (date: PartialDate) => void,
) {
  return renderWithProviders(
    <PartialDateSelect
      maxAge={90}
      allMilestones={MILESTONES}
      name="start"
      initialDate={initialDate as PartialDate | undefined}
      inputsEnabled={inputsEnabled}
      onChange={onChange}
    />,
  );
}

describe("PartialDateSelect", () => {
  it("tells of each change, and not of the date it first shows", async () => {
    const changes: PartialDate[] = [];
    const { user } = show("absolute-year 2012", true, (date) =>
      changes.push(date),
    );

    await screen.findByRole("button", { name: "Abs" });
    expect(changes).toEqual([]);
    await user.click(screen.getByRole("button", { name: "Present" }));

    expect(changes).toEqual(["present"]);
  });

  it("picks a year, then a month, then a day", async () => {
    const { user } = show("absolute-year 2012");

    expect(await screen.findByRole("button", { name: "Abs" })).toHaveAttribute(
      "aria-pressed",
      "true",
    );
    expect(value()).toBe("absolute-year 2012");
    // No day without a month.
    expect(screen.getByRole("combobox", { name: "Day" })).toHaveAttribute(
      "aria-disabled",
      "true",
    );

    await user.click(screen.getByRole("combobox", { name: "Month" }));
    await user.click(screen.getByRole("option", { name: "Jun" }));
    expect(value()).toBe("absolute-year-month 2012 6");
    await user.click(screen.getByRole("combobox", { name: "Day" }));
    await user.click(screen.getByRole("option", { name: "30th" }));
    expect(value()).toBe("absolute-year-month-day 2012 6 30");
  });

  it("goes back to no day or month", async () => {
    const { user } = show("absolute-year-month-day 2012 6 30");

    await user.click(await screen.findByRole("combobox", { name: "Day" }));
    await user.click(screen.getByRole("option", { name: "N/A" }));
    expect(value()).toBe("absolute-year-month 2012 6");

    await user.click(screen.getByRole("combobox", { name: "Day" }));
    await user.click(screen.getByRole("option", { name: "2nd" }));
    await user.click(screen.getByRole("combobox", { name: "Month" }));
    await user.click(screen.getByRole("option", { name: "N/A" }));
    // A day is nothing without its month.
    expect(value()).toBe("absolute-year 2012");
  });

  it("picks an age, in years or decades", async () => {
    const { user } = show();

    await user.click(await screen.findByRole("button", { name: "Rel" }));
    expect(value()).toBe("relative-year 20");
    await user.click(screen.getByRole("combobox", { name: "Year" }));
    await user.click(screen.getByRole("option", { name: "35" }));
    expect(value()).toBe("relative-year 35");

    await user.click(screen.getByRole("button", { name: "Decade" }));
    expect(value()).toBe("relative-decade 20");
    await user.click(screen.getByRole("combobox", { name: "Decade" }));
    expect(
      screen.getAllByRole("option").map((option) => option.textContent),
    ).toEqual(["0s", "10s", "20s", "30s", "40s", "50s", "60s", "70s", "80s"]);
    await user.click(screen.getByRole("option", { name: "40s" }));
    expect(value()).toBe("relative-decade 40");
  });

  it("picks a milestone, or the present, the start or the end", async () => {
    const { user } = show("milestone 7");

    expect(
      await screen.findByRole("combobox", { name: "Milestone" }),
    ).toHaveValue("Wedding");
    expect(value()).toBe("milestone 7");

    for (const [label, encoded] of [
      ["Present", "present"],
      ["Start", "start"],
      ["End", "end"],
    ]) {
      await user.click(screen.getByRole("button", { name: label }));
      expect(value()).toBe(encoded);
    }
  });

  it("changes nothing when inputs are off", async () => {
    show("absolute-year-month 2012 6", false);

    expect(await screen.findByRole("button", { name: "Rel" })).toBeDisabled();
    expect(screen.getByRole("combobox", { name: "Month" })).toHaveAttribute(
      "aria-disabled",
      "true",
    );
    expect(value()).toBe("absolute-year-month 2012 6");
  });
});
