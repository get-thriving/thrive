import { screen } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";

import { StrataSectionPlaceholder } from "#/core/infra/component/strata-section-placeholder";
import { renderWithProviders } from "#/core/testing/render";

describe("StrataSectionPlaceholder", () => {
  it("says where the section went, and goes there", async () => {
    const onClick = vi.fn();
    const { user } = renderWithProviders(
      <StrataSectionPlaceholder title="Notes" onClick={onClick} />,
    );

    await user.click(
      await screen.findByRole("button", {
        name: "→ notes · in its own column",
      }),
    );
    expect(onClick).toHaveBeenCalledOnce();
  });
});
