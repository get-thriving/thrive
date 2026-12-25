import { screen } from "@testing-library/react";
import { describe, expect, it } from "vitest";

import { BigPlanMilestonesLeftTag } from "#/core/apps/big_plans/sub/milestones/component/left-tag";
import { renderWithProviders } from "#/core/testing/render";

describe("BigPlanMilestonesLeftTag", () => {
  it("counts the milestones left", async () => {
    renderWithProviders(
      <>
        <BigPlanMilestonesLeftTag milestonesLeft={1} />
        <BigPlanMilestonesLeftTag milestonesLeft={4} />
      </>,
    );

    expect(await screen.findByText("1 milestone left")).toBeTruthy();
    expect(screen.getByText("4 milestones left")).toBeTruthy();
  });
});
