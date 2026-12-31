import { act, render, screen } from "@testing-library/react";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";

import { BarControls } from "#/core/infra/component/layout/bar-controls";
import { useStrataBar } from "#/core/infra/component/layout/strata-bar-context";
import { StrataColumnKeyContext } from "#/core/infra/component/layout/strata-column-key-context";

// Each control takes 100px; the bar has `room`.
let room = 1000;
const observers: Array<() => void> = [];

function Controls() {
  const bar = useStrataBar();
  const shown = 4 - (bar?.folded ?? 0);
  return (
    <>
      <p>
        folded {bar?.folded} in {bar?.title ?? "the column"}
      </p>
      {Array.from({ length: shown }, (_, i) => (
        <button key={i} className="MuiButton-root">
          {i}
        </button>
      ))}
    </>
  );
}

function resize(to: number) {
  room = to;
  act(() => observers.forEach((check) => check()));
}

describe("BarControls", () => {
  beforeEach(() => {
    vi.stubGlobal(
      "ResizeObserver",
      class {
        constructor(check: () => void) {
          observers.push(check);
        }
        observe() {}
        disconnect() {}
      },
    );
    vi.spyOn(HTMLElement.prototype, "scrollWidth", "get").mockImplementation(
      function (this: HTMLElement) {
        return this.querySelectorAll("button").length * 100;
      },
    );
    vi.spyOn(HTMLElement.prototype, "clientWidth", "get").mockImplementation(
      () => room,
    );
  });

  afterEach(() => {
    vi.unstubAllGlobals();
    vi.restoreAllMocks();
    observers.length = 0;
    room = 1000;
  });

  it("folds the last controls that do not fit, and unfolds them when there is room", () => {
    room = 250;
    render(
      <StrataColumnKeyContext.Provider value="habit">
        <BarControls title="Notes">
          <Controls />
        </BarControls>
      </StrataColumnKeyContext.Provider>,
    );
    expect(screen.getByText("folded 2 in Notes")).toBeTruthy();

    // Not yet the room the third one needed.
    resize(290);
    expect(screen.getByText("folded 2 in Notes")).toBeTruthy();

    resize(320);
    expect(screen.getByText("folded 1 in Notes")).toBeTruthy();

    resize(1000);
    expect(screen.getByText("folded 0 in Notes")).toBeTruthy();
  });

  it("folds nothing outside a column, which has no menu to fold into", () => {
    room = 50;
    render(
      <BarControls>
        <Controls />
      </BarControls>,
    );

    expect(screen.getByText("folded 0 in the column")).toBeTruthy();
  });
});
