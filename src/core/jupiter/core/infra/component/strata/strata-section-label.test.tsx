import { screen } from "@testing-library/react";
import { describe, expect, it } from "vitest";

import { StrataSectionLabel } from "#/core/infra/component/strata/strata-section-label";
import { renderWithProviders } from "#/core/testing/render";

describe("StrataSectionLabel", () => {
  it("heads a section, with what trails it", async () => {
    renderWithProviders(
      <>
        <StrataSectionLabel trailing="3">Habits</StrataSectionLabel>
        <StrataSectionLabel>Chores</StrataSectionLabel>
      </>,
    );

    expect((await screen.findByText("Habits")).nextSibling?.textContent).toBe(
      "3",
    );
    expect(screen.getByText("Chores").nextSibling).toBeNull();
  });
});
