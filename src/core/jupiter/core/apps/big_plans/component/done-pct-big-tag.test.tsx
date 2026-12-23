import { screen } from "@testing-library/react";
import { describe, expect, it } from "vitest";

import { BigPlanDonePctBigTag } from "#/core/apps/big_plans/component/done-pct-big-tag";
import { renderWithProviders } from "#/core/testing/render";

describe("BigPlanDonePctBigTag", () => {
  it.each([
    [true, 1, "Done 40% (1 milestone left)"],
    [true, 3, "Done 40% (3 milestones left)"],
    [true, 0, "Done 40%"],
    [false, 3, "Done 40%"],
  ])(
    "with milestones shown %s and %i left, reads its done part",
    async (shouldShowMilestonesLeft, milestonesLeft, text) => {
      const { container } = renderWithProviders(
        <BigPlanDonePctBigTag
          donePct={40}
          shouldShowMilestonesLeft={shouldShowMilestonesLeft}
          milestonesLeft={milestonesLeft}
        />,
      );

      await screen.findByText(/Done 40%/u);
      expect(container.textContent).toBe(text);
    },
  );
});
