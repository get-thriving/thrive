import { RecurringTaskPeriod } from "@jupiter/webapi-client";
import { screen } from "@testing-library/react";
import { describe, expect, it } from "vitest";

import { FeasabilityView } from "#/core/apps/time_plans/component/feasaibility-view";
import { aTimePlan } from "#/core/apps/time_plans/testing/time-plan";
import type { TimeAndEffortSummary } from "#/core/apps/time_plans/time-and-effort-summary";
import { renderWithProviders } from "#/core/testing/render";

function show(period: RecurringTaskPeriod, totalHours: number) {
  return renderWithProviders(
    <FeasabilityView
      timePlan={aTimePlan("9", { period })}
      timeAndEffortSummary={
        { planned: { totalHours } } as unknown as TimeAndEffortSummary
      }
    />,
  );
}

describe("FeasabilityView", () => {
  it("weighs the hours planned for a week against the waking ones", () => {
    show(RecurringTaskPeriod.WEEKLY, 40.4);

    expect(
      screen.getByText(
        "There are 168 hours in the week. Of these, 56 hours should be for sleep, leaving 112 hours for activity. You have planned 40 hours for this time plan.",
      ),
    ).toBeTruthy();
    expect(screen.getByText(/^You should have high confidence/u)).toBeTruthy();
  });

  it.each([
    [10, /^You should have low confidence/u],
    [16, /^This plan is critically unlikely to be completed/u],
  ])("is less sure of a day with %i hours planned", (hours, verdict) => {
    show(RecurringTaskPeriod.DAILY, hours);

    expect(screen.getByText(/There are 24 hours in the day/u)).toBeTruthy();
    expect(screen.getByText(verdict)).toBeTruthy();
  });
});
