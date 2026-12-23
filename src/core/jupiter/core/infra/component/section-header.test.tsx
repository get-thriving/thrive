import { screen } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";

import { SectionHeader } from "#/core/infra/component/section-header";
import { renderWithProviders } from "#/core/testing/render";

describe("SectionHeader", () => {
  it("collapses and expands the section", async () => {
    const onToggle = vi.fn();
    const { user } = renderWithProviders(
      <SectionHeader
        bodyId="notes-body"
        title="Notes"
        summary="3"
        collapsed={false}
        onToggle={onToggle}
      />,
    );

    const toggle = await screen.findByRole("button", {
      name: "Collapse Notes",
    });
    expect(toggle).toHaveAttribute("aria-expanded", "true");
    expect(toggle).toHaveAttribute("aria-controls", "notes-body");
    expect(toggle.textContent).toBe("▾Notes");
    expect(screen.getByText("3")).toBeTruthy();
    await user.click(toggle);
    expect(onToggle).toHaveBeenCalledOnce();
  });

  it("says a collapsed one can be expanded", async () => {
    renderWithProviders(
      <SectionHeader
        bodyId="notes-body"
        title="Notes"
        collapsed
        onToggle={() => {}}
      />,
    );

    expect(
      await screen.findByRole("button", { name: "Expand Notes" }),
    ).toHaveAttribute("aria-expanded", "false");
  });

  it("is a plain title with its actions, and splits out", async () => {
    const onSplit = vi.fn();
    const { user } = renderWithProviders(
      <SectionHeader
        bodyId="notes-body"
        title="Notes"
        actions={<button>Add</button>}
        splitAction={{ label: "Split Notes out", onClick: onSplit }}
      />,
    );

    expect(await screen.findByText("Notes")).toBeTruthy();
    expect(screen.getByRole("button", { name: "Add" })).toBeTruthy();
    expect(screen.queryByRole("button", { name: /Collapse/u })).toBeNull();
    await user.click(screen.getByRole("button", { name: "Split Notes out" }));
    expect(onSplit).toHaveBeenCalledOnce();
  });

  it("has no row with no title to show and nothing else to say", async () => {
    renderWithProviders(
      <>
        <SectionHeader bodyId="notes-body" title="Notes" hideTitle summary="" />
        <p>body</p>
      </>,
    );

    await screen.findByText("body");
    expect(document.querySelector("[data-strata-section-header]")).toBeNull();
  });
});
