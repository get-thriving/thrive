import { screen } from "@testing-library/react";
import { describe, expect, it } from "vitest";

import { SyncLink } from "#/core/infra/component/sync-link";
import { renderWithProviders } from "#/core/testing/render";

describe("SyncLink", () => {
  it("leads to what waits to be synced, saying how much", () => {
    renderWithProviders(<SyncLink count={3} />);

    const link = screen.getByRole("link", { name: "3 edits to sync" });
    expect(link.getAttribute("href")).toBe("/app/workspace/core/sync");
    expect(link.textContent).toContain("3");
  });

  it("says one edit as one", () => {
    renderWithProviders(<SyncLink count={1} />);

    expect(screen.getByRole("link", { name: "1 edit to sync" })).toBeTruthy();
  });

  it("is not there when nothing waits", () => {
    renderWithProviders(<SyncLink count={0} />);

    expect(screen.queryByRole("link")).toBeNull();
  });
});
