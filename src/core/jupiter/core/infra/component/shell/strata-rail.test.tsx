import { screen, within } from "@testing-library/react";
import { describe, expect, it } from "vitest";

import { StrataRail } from "#/core/infra/component/shell/strata-rail";
import { renderWithProviders } from "#/core/testing/render";

describe("StrataRail", () => {
  it("is the main navigation, with the collapse where it is wide", async () => {
    renderWithProviders(
      <StrataRail expanded canExpand onToggleExpanded={() => {}} />,
    );

    const nav = await screen.findByRole("navigation", { name: "Main" });
    expect(within(nav).getByText("Home")).toBeTruthy();
    expect(
      within(nav).getByRole("button", { name: "Collapse sidebar" }),
    ).toBeTruthy();
  });
});
