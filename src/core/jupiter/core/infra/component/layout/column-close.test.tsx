import { screen } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";

import { ColumnClose } from "#/core/infra/component/layout/column-close";
import { renderWithProviders } from "#/core/testing/render";

describe("ColumnClose", () => {
  it("closes a route column by going back to where it came from", async () => {
    renderWithProviders(
      <ColumnClose to="/habits" label="Close" title="Close (Esc)" />,
    );

    const link = await screen.findByRole("link", { name: "Close" });
    expect(link.getAttribute("href")).toBe("/habits");
    expect(link.hasAttribute("data-strata-close")).toBe(true);
    expect(link.getAttribute("title")).toBe("Close (Esc)");
  });

  it("folds a split section back by its own hand", async () => {
    const onClick = vi.fn();
    const { user } = renderWithProviders(
      <ColumnClose onClick={onClick} fold label="Fold" title="Fold back" />,
    );

    const button = await screen.findByRole("button", { name: "Fold" });
    expect(button.textContent).toBe("⇤");
    await user.click(button);
    expect(onClick).toHaveBeenCalledOnce();
  });
});
