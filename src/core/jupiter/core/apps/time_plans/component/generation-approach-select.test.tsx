import { TimePlanGenerationApproach } from "@jupiter/webapi-client";
import { screen } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";

import { TimePlanGenerationApproachSelect } from "#/core/apps/time_plans/component/generation-approach-select";
import { OnAPhone } from "#/core/testing/on-a-phone";
import { renderWithProviders } from "#/core/testing/render";

function picked(): string {
  return document.querySelector<HTMLInputElement>("input[name='approach']")!
    .value;
}

describe("TimePlanGenerationApproachSelect", () => {
  it("plans and makes tasks unless told otherwise, and changes when picked", async () => {
    const onChange = vi.fn();
    const { user } = renderWithProviders(
      <TimePlanGenerationApproachSelect
        name="approach"
        inputsEnabled
        onChange={onChange}
      />,
    );

    expect(picked()).toBe(TimePlanGenerationApproach.BOTH_PLAN_AND_TASK);
    await user.click(screen.getByRole("button", { name: "Only Plan" }));
    expect(picked()).toBe(TimePlanGenerationApproach.ONLY_PLAN);
    expect(onChange).toHaveBeenCalledWith(TimePlanGenerationApproach.ONLY_PLAN);
    // Picking the one picked keeps it.
    await user.click(screen.getByRole("button", { name: "Only Plan" }));
    expect(picked()).toBe(TimePlanGenerationApproach.ONLY_PLAN);
  });

  it("takes the value it is given, and says it short on a phone", () => {
    renderWithProviders(
      <OnAPhone>
        <TimePlanGenerationApproachSelect
          name="approach"
          inputsEnabled={false}
          value={TimePlanGenerationApproach.NONE}
        />
      </OnAPhone>,
    );

    expect(picked()).toBe(TimePlanGenerationApproach.NONE);
    expect(screen.getByRole("button", { name: "Both" })).toBeDisabled();
    expect(screen.getByRole("button", { name: "Plan" })).toBeTruthy();
  });
});
