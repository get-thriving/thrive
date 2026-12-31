import { screen } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";

import { BigPlanStack } from "#/core/apps/big_plans/component/stack";
import {
  aBigPlan,
  someBigPlanStats,
} from "#/core/apps/big_plans/testing/big-plan";
import { renderWithProviders } from "#/core/testing/render";
import { makeTopLevelInfo } from "#/core/testing/top-level-info";

describe("BigPlanStack", () => {
  it("shows a card a big plan, under its label, each with its own stats", async () => {
    const onClick = vi.fn();
    const { user } = renderWithProviders(
      <BigPlanStack
        topLevelInfo={makeTopLevelInfo()}
        label="This Quarter"
        bigPlans={[aBigPlan("3", "Move house"), aBigPlan("4", "Learn Dutch")]}
        bigPlanStatsByRefId={
          new Map([
            ["3", someBigPlanStats("3", 2, 0)],
            ["4", someBigPlanStats("4", 2, 0)],
          ])
        }
        showOptions={{ showDonePct: true }}
        onClick={onClick}
      />,
    );

    expect(await screen.findByText("This Quarter")).toBeTruthy();
    expect(screen.getAllByText("[0%]")).toHaveLength(2);
    await user.click(screen.getByText("Learn Dutch"));

    expect(onClick).toHaveBeenCalledWith(
      expect.objectContaining({ ref_id: "4" }),
    );
  });
});
