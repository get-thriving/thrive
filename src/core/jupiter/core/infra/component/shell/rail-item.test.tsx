import HomeIcon from "@mui/icons-material/Home";
import { screen } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";

import { RailItem } from "#/core/infra/component/shell/rail-item";
import { renderWithProviders } from "#/core/testing/render";

describe("RailItem", () => {
  it("is a link to its place, named beside the icon when wide", async () => {
    renderWithProviders(
      <RailItem
        label="Home"
        icon={HomeIcon}
        to="/app/workspace"
        expanded
        active
      />,
    );

    const link = await screen.findByRole("link", { name: "Home" });
    expect(link.getAttribute("href")).toBe("/app/workspace");
    expect(link.getAttribute("aria-current")).toBe("page");
    expect(link.textContent).toBe("Home");
  });

  it("is a button with a tooltip where there is only room for the icon", async () => {
    const onClick = vi.fn();
    const { user } = renderWithProviders(
      <RailItem
        label="More"
        icon={HomeIcon}
        expanded={false}
        onClick={onClick}
        ariaProps={{ "aria-haspopup": "menu" }}
      />,
    );

    const button = await screen.findByRole("button", { name: "More" });
    expect(button.textContent).toBe("");
    expect(button.getAttribute("aria-haspopup")).toBe("menu");
    expect(button.getAttribute("aria-current")).toBeNull();
    await user.hover(button);
    expect(await screen.findByRole("tooltip")).toHaveTextContent("More");
    await user.click(button);
    expect(onClick).toHaveBeenCalledOnce();
  });
});
