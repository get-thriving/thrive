import { describe, expect, it } from "vitest";

import { StrataDebugOverlay } from "#/core/infra/component/layout/strata-debug-overlay";
import type { StrataLayout } from "#/core/infra/strata/strata-layout-for";
import { renderWithProviders } from "#/core/testing/render";

describe("StrataDebugOverlay", () => {
  it("draws where the panels meet, their units, and the layout as text", async () => {
    const layout = {
      slots: [
        { left: 50, units: 2 },
        { left: 250, units: 1 },
      ],
      gutters: [{ left: 350 }],
      units: 4,
      unitPx: 100,
      description: "[2][1]_",
    } as unknown as StrataLayout;
    const { findByText } = renderWithProviders(
      <StrataDebugOverlay layout={layout} />,
    );

    expect((await findByText("X=4 · [2][1]_")).id).toBe("strata-debug-layout");
    const lines = Array.from(
      document.querySelectorAll<HTMLElement>(
        "#strata-debug-overlay > div:not(#strata-debug-layout)",
      ),
    ).map((line) => [line.style.left, line.dataset.solid === "true"]);
    expect(lines).toEqual([
      ["50px", true],
      ["150px", false],
      ["250px", true],
      ["350px", true],
    ]);
  });
});
