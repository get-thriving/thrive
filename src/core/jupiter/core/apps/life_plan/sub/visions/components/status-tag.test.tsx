import { VisionStatus } from "@jupiter/webapi-client";
import { screen } from "@testing-library/react";
import { describe, expect, it } from "vitest";

import { VisionStatusTag } from "#/core/apps/life_plan/sub/visions/components/status-tag";
import { visionStatusLabel } from "#/core/apps/life_plan/sub/visions/status";
import { renderWithProviders } from "#/core/testing/render";

describe("VisionStatusTag", () => {
  it.each([
    [VisionStatus.ACTIVE, "MuiChip-colorSuccess"],
    [VisionStatus.DRAFT, "MuiChip-colorWarning"],
    [VisionStatus.OLD, "MuiChip-colorDefault"],
  ])("colors a %s vision", async (status, color) => {
    renderWithProviders(<VisionStatusTag visionStatus={status} />);

    const chip = (await screen.findByText(visionStatusLabel(status))).closest(
      ".MuiChip-root",
    )!;
    expect(chip.className).toContain(color);
  });
});
