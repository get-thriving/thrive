import { screen } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";

import { MilestoneSelect } from "#/core/apps/life_plan/sub/milestones/components/select";
import { aMilestone } from "#/core/apps/life_plan/testing/life-plan";
import { renderWithProviders } from "#/core/testing/render";

const MILESTONES = [
  aMilestone("1", "Wedding", "1", "2024-09-01"),
  aMilestone("2", "Graduation", "2", "2012-06-30"),
];

function value(): string {
  return document.querySelector<HTMLInputElement>("input[name='milestone']")!
    .value;
}

describe("MilestoneSelect", () => {
  it("lists the milestones by date, and picks one", async () => {
    const onChange = vi.fn();
    const { user } = renderWithProviders(
      <MilestoneSelect
        name="milestone"
        label="Milestone"
        inputsEnabled
        disabled={false}
        allMilestones={MILESTONES}
        defaultValue="1"
        onChange={onChange}
      />,
    );

    const field = await screen.findByRole("combobox", { name: "Milestone" });
    expect(field).toHaveValue("Wedding");
    expect(value()).toBe("1");
    await user.click(field);
    expect(
      screen.getAllByRole("option").map((option) => option.textContent),
    ).toEqual(["30/06/2012 Graduation", "01/09/2024 Wedding"]);
    await user.click(
      screen.getByRole("option", { name: "30/06/2012 Graduation" }),
    );
    expect(value()).toBe("2");
    expect(onChange).toHaveBeenCalledWith("2");
  });

  it("sends nothing when there is no milestone, or one it does not know", async () => {
    renderWithProviders(
      <MilestoneSelect
        name="milestone"
        label="Milestone"
        inputsEnabled={false}
        disabled
        allMilestones={MILESTONES}
        value="99"
      />,
    );

    expect(
      await screen.findByRole("combobox", { name: "Milestone" }),
    ).toBeDisabled();
    expect(value()).toBe("");
  });
});
