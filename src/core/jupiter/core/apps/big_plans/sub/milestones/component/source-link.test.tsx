import { screen } from "@testing-library/react";
import { describe, expect, it } from "vitest";

import { BigPlanMilestoneSourceLink } from "#/core/apps/big_plans/sub/milestones/component/source-link";
import { renderWithProviders } from "#/core/testing/render";

describe("BigPlanMilestoneSourceLink", () => {
  it("links to the milestone's big plan", async () => {
    renderWithProviders(<BigPlanMilestoneSourceLink bigPlanId="3" />);

    expect(
      (await screen.findByRole("link", { name: "Big Plan" })).getAttribute(
        "href",
      ),
    ).toBe("/app/workspace/apps/big-plans/3");
  });
});
