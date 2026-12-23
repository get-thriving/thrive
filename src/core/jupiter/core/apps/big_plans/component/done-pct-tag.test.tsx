import { screen } from "@testing-library/react";
import { describe, expect, it } from "vitest";

import { BigPlanDonePctTag } from "#/core/apps/big_plans/component/done-pct-tag";
import { renderWithProviders } from "#/core/testing/render";

describe("BigPlanDonePctTag", () => {
  it.each([
    [0, "MuiChip-colorError"],
    [40, "MuiChip-colorInfo"],
    [100, "MuiChip-colorSuccess"],
  ])("shows %i%% done in its colour", async (donePct, colour) => {
    renderWithProviders(<BigPlanDonePctTag donePct={donePct} />);

    const chip = (await screen.findByText(`[${donePct}%]`)).closest(
      ".MuiChip-root",
    )!;
    expect(chip.classList.contains(colour)).toBe(true);
  });
});
