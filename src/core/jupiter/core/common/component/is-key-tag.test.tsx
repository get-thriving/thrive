import { screen } from "@testing-library/react";
import { describe, expect, it } from "vitest";

import { IsKeyTag } from "#/core/common/component/is-key-tag";
import { renderWithProviders } from "#/core/testing/render";

describe("IsKeyTag", () => {
  it("marks a key entity, filled or outlined", async () => {
    renderWithProviders(<IsKeyTag isKey outlined />);

    const chip = (await screen.findByText("🔑")).closest(".MuiChip-root")!;
    expect(chip.className).toContain("MuiChip-outlined");
  });

  it("marks nothing that is not key", async () => {
    renderWithProviders(
      <>
        <p>page</p>
        <IsKeyTag isKey={false} />
      </>,
    );

    await screen.findByText("page");
    expect(screen.queryByText("🔑")).toBeNull();
  });
});
