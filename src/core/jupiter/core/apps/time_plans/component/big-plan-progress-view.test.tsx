import { TimePlanActivityDoneness } from "@jupiter/webapi-client";
import { screen } from "@testing-library/react";
import { describe, expect, it } from "vitest";

import { aBigPlan } from "#/core/apps/big_plans/testing/big-plan";
import { computeBigPlanProgressSummary } from "#/core/apps/time_plans/big-plan-progress-summary";
import { BigPlanProgressView } from "#/core/apps/time_plans/component/big-plan-progress-view";
import {
  ACTIVITIES,
  BIG_PLAN_STATS,
  targetMaps,
} from "#/core/apps/time_plans/testing/plan-world";
import { renderWithProviders } from "#/core/testing/render";

function rows(): string[][] {
  return (screen.getAllByRole("row") as HTMLTableRowElement[]).map((row) =>
    [...row.cells].map((cell) => cell.textContent ?? ""),
  );
}

describe("BigPlanProgressView", () => {
  it("counts the big plans of the plan by feasibility and doneness, and their tasks", () => {
    renderWithProviders(
      <BigPlanProgressView
        summary={computeBigPlanProgressSummary({
          timePlanActivities: ACTIVITIES,
          targetBigPlansByRefId: targetMaps().targetBigPlansByRefId,
          bigPlanStatsByRefId: BIG_PLAN_STATS,
          activityDoneness: { "24": TimePlanActivityDoneness.WORKING },
          completedNontargetBigPlans: [aBigPlan("30", "Paint the fence")],
        })}
      />,
    );

    expect(rows()).toEqual([
      ["Category", "Planned", "Achieved", "Task Progress"],
      ["Big Plans", "Finished", "Working", "Not Started"],
      ["Total", "1", "0 [0%]", "1 [100%]", "0 [0%]", "1/4 [25%]"],
      ["Must Do", "0", "0", "0", "0", "-"],
      ["Nice To Have", "0", "0", "0", "0", "-"],
      ["Stretch", "1", "0 [0%]", "1 [100%]", "0 [0%]", "1/4 [25%]"],
      ["Done outside time plan", "-", "1", "-", "-", "-"],
    ]);
  });
});
