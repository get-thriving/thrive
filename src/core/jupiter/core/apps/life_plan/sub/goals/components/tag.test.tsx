import { screen } from "@testing-library/react";
import { describe, expect, it } from "vitest";

import { GoalTag } from "#/core/apps/life_plan/sub/goals/components/tag";
import { aGoal } from "#/core/apps/life_plan/testing/life-plan";
import { renderWithProviders } from "#/core/testing/render";

describe("GoalTag", () => {
  it("names the goal", async () => {
    renderWithProviders(<GoalTag goal={aGoal("1", "Run", "2")} />);

    expect(await screen.findByText("🎯 Run")).toBeTruthy();
  });
});
