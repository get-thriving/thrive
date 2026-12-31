import { fireEvent, render, screen } from "@testing-library/react";
import { describe, expect, it } from "vitest";

import { ProductScreens } from "~/components/product-screens";
import { SAMPLE_SCREENS } from "~/components/sample-screens";

function shown() {
  return screen
    .getAllByRole("tabpanel", { hidden: true })
    .filter((panel) => !panel.hidden)
    .map((panel) => panel.id);
}

describe("the product's screens", () => {
  it("has a tab a screen, and shows the first", () => {
    render(<ProductScreens />);

    expect(screen.getAllByRole("tab").map((tab) => tab.textContent)).toEqual(
      SAMPLE_SCREENS.map((s) => s.label),
    );
    expect(shown()).toEqual([`screen-panel-${SAMPLE_SCREENS[0].id}`]);
    expect(screen.getAllByRole("tab")[0]).toHaveAttribute(
      "aria-selected",
      "true",
    );
  });

  it("keeps every screen in the page, for reading without scripts", () => {
    render(<ProductScreens />);

    expect(screen.getAllByRole("tabpanel", { hidden: true })).toHaveLength(
      SAMPLE_SCREENS.length,
    );
  });

  it("shows the screen whose tab is clicked", () => {
    render(<ProductScreens />);

    fireEvent.click(screen.getByRole("tab", { name: SAMPLE_SCREENS[3].label }));

    expect(shown()).toEqual([`screen-panel-${SAMPLE_SCREENS[3].id}`]);
  });

  it("moves between the tabs with the arrows, Home and End, round the ends", () => {
    render(<ProductScreens />);
    const tabs = screen.getAllByRole("tab");
    const last = SAMPLE_SCREENS.length - 1;

    fireEvent.keyDown(tabs[0], { key: "ArrowLeft" });
    expect(shown()).toEqual([`screen-panel-${SAMPLE_SCREENS[last].id}`]);
    expect(tabs[last]).toHaveFocus();

    fireEvent.keyDown(tabs[last], { key: "ArrowRight" });
    expect(shown()).toEqual([`screen-panel-${SAMPLE_SCREENS[0].id}`]);

    fireEvent.keyDown(tabs[0], { key: "End" });
    expect(shown()).toEqual([`screen-panel-${SAMPLE_SCREENS[last].id}`]);

    fireEvent.keyDown(tabs[last], { key: "Home" });
    expect(shown()).toEqual([`screen-panel-${SAMPLE_SCREENS[0].id}`]);
    expect(tabs[0]).toHaveAttribute("tabindex", "0");
    expect(tabs[1]).toHaveAttribute("tabindex", "-1");
  });

  it("ignores any other key", () => {
    render(<ProductScreens />);

    fireEvent.keyDown(screen.getAllByRole("tab")[0], { key: "a" });

    expect(shown()).toEqual([`screen-panel-${SAMPLE_SCREENS[0].id}`]);
  });

  it("previews the screens as on a computer or on a phone", () => {
    const { container } = render(<ProductScreens />);
    const frame = container.querySelector(".product-frame")!;

    expect(frame).toHaveAttribute("data-view", "desktop");
    fireEvent.click(screen.getByRole("button", { name: "Mobile" }));

    expect(frame).toHaveAttribute("data-view", "mobile");
    expect(screen.getByRole("button", { name: "Mobile" })).toHaveAttribute(
      "aria-pressed",
      "true",
    );
    expect(screen.getByRole("button", { name: "Desktop" })).toHaveAttribute(
      "aria-pressed",
      "false",
    );
  });
});
