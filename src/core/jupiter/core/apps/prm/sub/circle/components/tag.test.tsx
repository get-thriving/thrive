import { screen } from "@testing-library/react";
import { describe, expect, it } from "vitest";

import { CircleTag } from "#/core/apps/prm/sub/circle/components/tag";
import { aCircle } from "#/core/apps/prm/testing/prm";
import { renderWithProviders } from "#/core/testing/render";

describe("CircleTag", () => {
  it("names the circle", async () => {
    renderWithProviders(<CircleTag circle={aCircle("1", "Family")} />);

    const chip = (await screen.findByText("⭕ Family")).closest(
      ".MuiChip-root",
    )!;
    expect(chip.className).toContain("MuiChip-colorInfo");
  });
});
