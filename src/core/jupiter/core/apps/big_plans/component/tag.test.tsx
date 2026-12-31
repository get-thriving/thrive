import { screen } from "@testing-library/react";
import { describe, expect, it } from "vitest";

import { BigPlanTag } from "#/core/apps/big_plans/component/tag";
import { aBigPlan } from "#/core/apps/big_plans/testing/big-plan";
import { renderWithProviders } from "#/core/testing/render";

describe("BigPlanTag", () => {
  it("names the big plan", async () => {
    renderWithProviders(<BigPlanTag bigPlan={aBigPlan("3", "Move house")} />);

    expect(await screen.findByText("Move house")).toBeTruthy();
  });
});
