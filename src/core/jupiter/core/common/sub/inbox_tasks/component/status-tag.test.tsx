import { screen } from "@testing-library/react";
import { describe, expect, it } from "vitest";
import { InboxTaskStatus } from "@jupiter/webapi-client";

import { InboxTaskStatusTag } from "#/core/common/sub/inbox_tasks/component/status-tag";
import { renderWithProviders } from "#/core/testing/render";

describe("InboxTaskStatusTag", () => {
  it("names the status in its colour, or shows its icon", async () => {
    renderWithProviders(
      <>
        <InboxTaskStatusTag status={InboxTaskStatus.BLOCKED} outlined />
        <InboxTaskStatusTag status={InboxTaskStatus.DONE} format="icon" />
      </>,
    );

    const chip = (await screen.findByText("Blocked")).closest(".MuiChip-root")!;
    expect(chip.className).toContain("MuiChip-colorWarning");
    expect(chip.className).toContain("MuiChip-outlined");
    expect(screen.getByText("✅")).toBeTruthy();
  });
});
