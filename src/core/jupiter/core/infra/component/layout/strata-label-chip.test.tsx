import { screen } from "@testing-library/react";
import { describe, expect, it } from "vitest";

import { StrataLabelChip } from "#/core/infra/component/layout/strata-label-chip";
import { renderWithProviders } from "#/core/testing/render";

describe("StrataLabelChip", () => {
  it("dims the letters typed, and is hidden from readers", async () => {
    renderWithProviders(
      <StrataLabelChip label="sdf" typed={1} data-testid="chip" />,
    );

    const chip = await screen.findByTestId("chip");
    expect(chip.getAttribute("aria-hidden")).toBe("true");
    expect(chip.firstElementChild?.textContent).toBe("s");
    expect(chip.textContent).toBe("sdf");
  });
});
