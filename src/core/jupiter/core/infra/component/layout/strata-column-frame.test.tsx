import { fireEvent, render, screen } from "@testing-library/react";
import { useContext } from "react";
import { describe, expect, it, vi } from "vitest";

import { StrataColumnFocusContext } from "#/core/infra/component/layout/strata-column-focus-context";
import { StrataColumnFrame } from "#/core/infra/component/layout/strata-column-frame";
import { useStrataColumnKey } from "#/core/infra/component/layout/strata-column-key-context";
import type { StrataPlacedSlot } from "#/core/infra/strata/strata-layout-for";
import { renderWithProviders } from "#/core/testing/render";

function column(overrides: Partial<StrataPlacedSlot> = {}): StrataPlacedSlot {
  return {
    key: "habit",
    state: "open",
    left: 300,
    width: 400,
    contentWidth: 400,
    focused: false,
    alone: false,
    fullScreen: false,
    inFocusedSubject: false,
    ...overrides,
  } as StrataPlacedSlot;
}

function Content() {
  const key = useStrataColumnKey();
  const focused = useContext(StrataColumnFocusContext);
  return (
    <>
      <header data-strata-header>
        <span>Walk</span>
        <button data-strata-close>Close</button>
      </header>
      <p>
        {key} {focused ? "focused" : "not focused"}
      </p>
      <div data-strata-item tabIndex={-1} id="item">
        <a href="#x">Item</a>
        <input aria-label="Field" />
      </div>
    </>
  );
}

function show(slot: StrataPlacedSlot | null, onFocus = vi.fn()) {
  renderWithProviders(
    <StrataColumnFrame
      id="leaf-panel"
      column={slot}
      label="Walk"
      onFocus={onFocus}
      fallbackLeft={64}
      animate
    >
      <Content />
    </StrataColumnFrame>,
  );
  return onFocus;
}

function frame(): HTMLElement {
  return document.getElementById("leaf-panel")!;
}

describe("StrataColumnFrame", () => {
  it("places the column where the layout says, and tells its content which it is", async () => {
    show(column({ focused: true, inFocusedSubject: true }));

    expect(await screen.findByText("habit focused")).toBeTruthy();
    expect(frame().style.left).toBe("300px");
    expect(frame().style.width).toBe("400px");
    expect(frame().dataset.strataColumnKey).toBe("habit");
    expect(frame().dataset.focused).toBe("true");
    expect(frame().dataset.subjectFocused).toBe("true");
    expect(frame().dataset.animate).toBe("true");
  });

  it("fills the room left before the layout has placed it", async () => {
    show(null);

    expect(await screen.findByText("focused", { exact: false })).toBeTruthy();
    expect(frame().style.left).toBe("64px");
    expect(frame().style.width).toBe("calc(100vw - 64px)");
  });

  it("is a strip that shows the column when folded", async () => {
    const onFocus = show(column({ state: "spine", edgeLabel: "left" }));

    const spine = await screen.findByRole("button", { name: "Show Walk" });
    expect(spine.textContent).toBe("‹ Walk");
    expect(frame().dataset.folded).toBe("true");
    fireEvent.click(spine);
    expect(onFocus).toHaveBeenCalledOnce();
  });

  it("keeps the width its content had while it is folded", async () => {
    const at = (slot: StrataPlacedSlot) => (
      <StrataColumnFrame
        id="leaf-panel"
        column={slot}
        label="Walk"
        onFocus={vi.fn()}
        fallbackLeft={64}
        animate
      >
        <Content />
      </StrataColumnFrame>
    );
    const contentWidth = () =>
      getComputedStyle(frame().querySelector("[data-strata-content]")!).width;
    const { rerender } = render(at(column()));
    expect(contentWidth()).toBe("400px");

    rerender(at(column({ state: "spine", width: 10, contentWidth: 10 })));
    expect(frame().style.width).toBe("10px");
    expect(contentWidth()).toBe("400px");

    rerender(at(column({ width: 300, contentWidth: 300 })));
    expect(contentWidth()).toBe("300px");
  });

  it("comes in whole when what peeks is tabbed into", async () => {
    const onFocus = show(column({ state: "partial" }));

    expect(
      await screen.findByRole("button", { name: "Show Walk" }),
    ).toBeTruthy();
    expect(frame().dataset.peek).toBe("true");
    fireEvent.focus(screen.getByLabelText("Field"));
    expect(onFocus).toHaveBeenCalledOnce();
  });

  it("is focused by a click on its header, but not on its close", async () => {
    const onFocus = show(column());

    fireEvent.click(await screen.findByText("Walk"));
    expect(onFocus).toHaveBeenCalledOnce();
    fireEvent.click(screen.getByRole("button", { name: "Close" }));
    expect(onFocus).toHaveBeenCalledOnce();
  });

  it("picks the item a click lands in, but leaves a field its focus", async () => {
    show(column({ focused: true }));

    fireEvent.click(await screen.findByRole("link", { name: "Item" }));
    expect(document.activeElement?.id).toBe("item");

    const field = screen.getByLabelText("Field");
    field.focus();
    fireEvent.click(field);
    expect(document.activeElement).toBe(field);
  });
});
