import type { AspectSummary, EntityId } from "@jupiter/webapi-client";
import { RecurringTaskPeriod } from "@jupiter/webapi-client";
import { screen } from "@testing-library/react";
import { describe, expect, it } from "vitest";

import { TimePlanStack } from "#/core/apps/time_plans/component/stack";
import { aTimePlan } from "#/core/apps/time_plans/testing/time-plan";
import { renderWithProviders } from "#/core/testing/render";
import { makeTopLevelInfo } from "#/core/testing/top-level-info";

describe("TimePlanStack", () => {
  it("shows a card a plan, under its label, with the aspects it is linked to", () => {
    renderWithProviders(
      <TimePlanStack
        topLevelInfo={makeTopLevelInfo()}
        label="Plans"
        timePlans={[
          aTimePlan("9"),
          aTimePlan("10", {
            name: "Daily plan for 2026-06-15" as never,
            period: RecurringTaskPeriod.DAILY,
          }),
        ]}
        timePlanAspectRefIds={new Map([["9", ["2", "7"] as EntityId[]]])}
        allAspectsByRefId={
          new Map([["2", { ref_id: "2", name: "Work" } as AspectSummary]])
        }
      />,
    );

    expect(screen.getByText("Plans")).toBeTruthy();
    const links = screen.getAllByRole("link");
    expect(links.map((link) => link.getAttribute("href"))).toEqual([
      "/app/workspace/apps/time-plans/9",
      "/app/workspace/apps/time-plans/10",
    ]);
    expect(links[0].textContent).toContain("Work");
    expect(links[1].textContent).toContain("Daily");
  });
});
