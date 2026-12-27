import { screen } from "@testing-library/react";
import { describe, expect, it } from "vitest";

import { SyncChip } from "#/core/common/component/sync-chip";
import { renderWithProviders } from "#/core/testing/render";

describe("SyncChip", () => {
  it("says an entity edited since its tasks were made is not synced", () => {
    renderWithProviders(
      <SyncChip
        kind="chore"
        entity={{ ref_id: "7", sync_pending_since: "2026-06-02T09:00:00Z" }}
      />,
    );

    expect(screen.getByText("Not synced")).toBeTruthy();
    expect(
      document
        .querySelector("[data-chore-sync-pending]")!
        .getAttribute("data-chore-sync-pending"),
    ).toBe("7");
  });

  it("says nothing of an entity in sync", () => {
    renderWithProviders(
      <SyncChip
        kind="chore"
        entity={{ ref_id: "7", sync_pending_since: null }}
      />,
    );

    expect(screen.queryByText("Not synced")).toBeNull();
  });
});
