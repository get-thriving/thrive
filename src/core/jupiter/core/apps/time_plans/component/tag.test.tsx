import { screen } from "@testing-library/react";
import { describe, expect, it } from "vitest";

import { TimePlanTag } from "#/core/apps/time_plans/component/tag";
import { aTimePlan } from "#/core/apps/time_plans/testing/time-plan";
import { renderWithProviders } from "#/core/testing/render";

describe("TimePlanTag", () => {
  it("names the time plan", () => {
    renderWithProviders(<TimePlanTag timePlan={aTimePlan("9")} />);

    expect(screen.getByText("Weekly plan for 2026 W25")).toBeTruthy();
  });
});
