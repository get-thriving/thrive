import { afterEach, describe, expect, it, vi } from "vitest";

import {
  STRATA_NAV_KEY_ATTRIBUTE,
  strataClearRemembered,
  strataColumnScroller,
  strataColumnScrolls,
  strataScrollColumn,
  strataScrollFocusedColumn,
} from "#/core/infra/component/layout/strata-scroll-column";
import { loadNavPosition, saveNavPosition } from "#/core/infra/nav-restoration";

function setUp(focused = false) {
  document.body.innerHTML = `
    <section data-strata-column ${focused ? 'data-focused="true"' : ""} id="column">
      <div data-strata-scroll ${STRATA_NAV_KEY_ATTRIBUTE}="/habits" id="scroller">
        <a data-strata-item data-strata-remembered tabindex="0" id="a"></a>
        <a data-strata-item tabindex="0" id="b"></a>
        <section data-strata-column>
          <div data-strata-scroll id="inner"><i data-strata-remembered id="kept"></i></div>
        </section>
      </div>
    </section>`;
  const scroller = document.getElementById("scroller")!;
  Object.defineProperty(scroller, "scrollHeight", { value: 3000 });
  Object.defineProperty(scroller, "clientHeight", { value: 500 });
  scroller.scrollTo = vi.fn() as typeof scroller.scrollTo;
  for (const item of document.querySelectorAll<HTMLElement>(
    "[data-strata-item]",
  )) {
    item.scrollIntoView = () => {};
  }
  return {
    column: document.getElementById("column")!,
    scroller: scroller as HTMLElement & { scrollTo: ReturnType<typeof vi.fn> },
  };
}

describe("scrolling a column", () => {
  afterEach(() => {
    document.body.innerHTML = "";
    window.sessionStorage.clear();
  });

  it("finds the column's own scroller, and whether it scrolls", () => {
    const { column, scroller } = setUp();

    expect(strataColumnScroller(column)).toBe(scroller);
    expect(strataColumnScrolls(column)).toBe(true);
    expect(strataColumnScrolls(document.createElement("section"))).toBe(false);
  });

  it("clears only the column's own remembered item", () => {
    const { column } = setUp();

    strataClearRemembered(column);

    expect(
      document.getElementById("a")!.hasAttribute("data-strata-remembered"),
    ).toBe(false);
    expect(
      document.getElementById("kept")!.hasAttribute("data-strata-remembered"),
    ).toBe(true);
  });

  it("jumps to the bottom, and to the top forgetting where j and k were", () => {
    const { column, scroller } = setUp();
    saveNavPosition("/habits", { section: null, item: "a" });

    expect(strataScrollColumn(column, "bottom")).toBe(true);
    expect(scroller.scrollTo).toHaveBeenLastCalledWith({
      left: 0,
      top: 3000,
      behavior: "instant",
    });
    expect(loadNavPosition("/habits")).not.toBeNull();

    strataScrollColumn(column, "top");
    expect(scroller.scrollTo).toHaveBeenLastCalledWith({
      left: 0,
      top: 0,
      behavior: "instant",
    });
    expect(loadNavPosition("/habits")).toBeNull();
    expect(strataScrollColumn(document.createElement("section"), "top")).toBe(
      false,
    );
  });

  it("scrolls the focused column and takes the selection to its end", () => {
    setUp(true);

    expect(strataScrollFocusedColumn("bottom")).toBe(true);
    expect(document.activeElement?.id).toBe("b");

    document.body.innerHTML = "";
    expect(strataScrollFocusedColumn("top")).toBe(false);
  });
});
