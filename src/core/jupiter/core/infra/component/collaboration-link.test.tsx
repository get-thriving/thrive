import { screen } from "@testing-library/react";
import { describe, expect, it } from "vitest";

import { CollaborationLink } from "#/core/infra/component/collaboration-link";
import { renderWithProviders } from "#/core/testing/render";

describe("CollaborationLink", () => {
  it("leads to collaboration, with how many wait there", async () => {
    renderWithProviders(<CollaborationLink count={150} />);

    const link = await screen.findByRole("link", { name: "Collaboration" });
    expect(link.getAttribute("href")).toBe("/app/workspace/core/collaboration");
    expect(screen.getByText("99+")).toBeTruthy();
  });
});
