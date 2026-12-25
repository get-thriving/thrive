import { renderHook } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";

import {
  StrataColumnsContext,
  type StrataColumnsApi,
} from "#/core/infra/component/layout/strata-columns-context";
import {
  strataItemOpensColumn,
  useStrataAfterOpen,
} from "#/core/infra/component/layout/use-strata-after-open";

function item(html: string, selectable = false): HTMLElement {
  const element = document.createElement("li");
  element.innerHTML = html;
  if (selectable) {
    element.setAttribute("data-strata-selectable", "");
  }
  return element;
}

describe("strataItemOpensColumn", () => {
  it("is an item with a link that is not picked", () => {
    expect(strataItemOpensColumn(item('<a href="/a">A</a>'))).toBe(true);
    expect(strataItemOpensColumn(item('<a href="/a">A</a>', true))).toBe(false);
    expect(strataItemOpensColumn(item("<button>Do</button>"))).toBe(false);
  });
});

describe("useStrataAfterOpen", () => {
  it("moves the focus into the column an item opened", () => {
    const focusIn = vi.fn();
    const { result } = renderHook(() => useStrataAfterOpen(), {
      wrapper: ({ children }) => (
        <StrataColumnsContext.Provider
          value={{ focusIn } as unknown as StrataColumnsApi}
        >
          {children}
        </StrataColumnsContext.Provider>
      ),
    });

    result.current(item("<button>Do</button>"));
    expect(focusIn).not.toHaveBeenCalled();
    result.current(item('<a href="/a">A</a>'));
    expect(focusIn).toHaveBeenCalledTimes(1);
  });

  it("does nothing outside the columns", () => {
    const { result } = renderHook(() => useStrataAfterOpen());

    expect(() => result.current(item('<a href="/a">A</a>'))).not.toThrow();
  });
});
