import { TimePlanActivityKind } from "@jupiter/webapi-client";
import { screen } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";

import { TimePlanActivitKindSelect } from "#/core/apps/time_plans/sub/activity/component/kind-select";
import { renderWithProviders } from "#/core/testing/render";

function picked(): string {
  return document.querySelector<HTMLInputElement>("input[name='kind']")!.value;
}

describe("TimePlanActivitKindSelect", () => {
  it("picks whether an activity is to finish its target or to make progress on it", async () => {
    const onChange = vi.fn();
    const { user } = renderWithProviders(
      <TimePlanActivitKindSelect
        name="kind"
        defaultValue={TimePlanActivityKind.FINISH}
        inputsEnabled
        onChange={onChange}
      />,
    );

    expect(picked()).toBe(TimePlanActivityKind.FINISH);
    await user.click(screen.getByRole("button", { name: "Make Progress" }));

    expect(picked()).toBe(TimePlanActivityKind.MAKE_PROGRESS);
    expect(onChange).toHaveBeenCalledWith(TimePlanActivityKind.MAKE_PROGRESS);
  });

  it("can be shut", () => {
    renderWithProviders(
      <TimePlanActivitKindSelect
        name="kind"
        defaultValue={TimePlanActivityKind.FINISH}
        inputsEnabled={false}
      />,
    );

    expect(screen.getByRole("button", { name: "Finish" })).toBeDisabled();
  });
});
