import { screen } from "@testing-library/react";
import { describe, expect, it } from "vitest";

import { PanelNewAction } from "#/core/infra/component/layout/panel-new-action";
import { renderWithProviders } from "#/core/testing/render";

describe("PanelNewAction", () => {
  it("is a New button to where the item is made", async () => {
    renderWithProviders(
      <PanelNewAction kind="trunk" link="/app/workspace/habits/new" />,
    );

    const link = await screen.findByRole("link", { name: "New" });
    expect(link.getAttribute("href")).toBe("/app/workspace/habits/new");
    expect(link.id).toBe("trunk-new-leaf-entity");
  });
});
