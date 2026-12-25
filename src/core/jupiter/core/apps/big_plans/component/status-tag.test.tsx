import { BigPlanStatus } from "@jupiter/webapi-client";
import { screen } from "@testing-library/react";
import { describe, expect, it } from "vitest";

import { BigPlanStatusTag } from "#/core/apps/big_plans/component/status-tag";
import { renderWithProviders } from "#/core/testing/render";

describe("BigPlanStatusTag", () => {
  it.each([
    [BigPlanStatus.NOT_STARTED, "Not Started", "MuiChip-colorInfo"],
    [BigPlanStatus.IN_PROGRESS, "In Progress", "MuiChip-colorWarning"],
    [BigPlanStatus.BLOCKED, "Blocked", "MuiChip-colorWarning"],
    [BigPlanStatus.DONE, "Done", "MuiChip-colorSuccess"],
    [BigPlanStatus.NOT_DONE, "Not Done", "MuiChip-colorError"],
  ])("names %s in its colour", async (status, name, colour) => {
    renderWithProviders(<BigPlanStatusTag status={status} />);

    const chip = (await screen.findByText(name)).closest(".MuiChip-root")!;
    expect(chip.classList.contains(colour)).toBe(true);
  });

  it("can show the status as an icon", async () => {
    renderWithProviders(
      <BigPlanStatusTag status={BigPlanStatus.DONE} format="icon" />,
    );

    expect(await screen.findByText("✅")).toBeTruthy();
  });
});
