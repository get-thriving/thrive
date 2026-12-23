import { TimePlanActivityFeasability } from "@jupiter/webapi-client";
import { screen } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";

import { TimePlanActivityFeasabilitySelect } from "#/core/apps/time_plans/sub/activity/component/feasability-select";
import { renderWithProviders } from "#/core/testing/render";

function picked(): string {
  return document.querySelector<HTMLInputElement>("input[name='feasability']")!
    .value;
}

describe("TimePlanActivityFeasabilitySelect", () => {
  it("picks how feasible an activity is", async () => {
    const onChange = vi.fn();
    const { user } = renderWithProviders(
      <TimePlanActivityFeasabilitySelect
        name="feasability"
        defaultValue={TimePlanActivityFeasability.MUST_DO}
        inputsEnabled
        onChange={onChange}
      />,
    );

    await user.click(screen.getByRole("button", { name: "Stretch" }));
    expect(picked()).toBe(TimePlanActivityFeasability.STRETCH);
    await user.click(screen.getByRole("button", { name: "Stretch" }));
    expect(picked()).toBe(TimePlanActivityFeasability.STRETCH);
    expect(onChange).toHaveBeenCalledTimes(1);
  });

  it("starts at its default, and can be shut", () => {
    renderWithProviders(
      <TimePlanActivityFeasabilitySelect
        name="feasability"
        defaultValue={TimePlanActivityFeasability.MUST_DO}
        inputsEnabled={false}
      />,
    );

    expect(screen.getByRole("button", { name: "Nice To Have" })).toBeDisabled();
    expect(picked()).toBe(TimePlanActivityFeasability.MUST_DO);
  });
});
