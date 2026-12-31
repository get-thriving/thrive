import { renderHook } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";

import {
  StrataColumnsContext,
  type StrataColumnsApi,
} from "#/core/infra/component/layout/strata-columns-context";
import { useStrataColumn } from "#/core/infra/component/layout/use-strata-column";
import { DisplayType } from "#/core/infra/component/use-nested-entities";

describe("useStrataColumn", () => {
  it("takes the panel's place among the columns", () => {
    const slot = { left: 40 };
    const api = {
      columnFor: vi.fn(() => slot),
      offsetLeft: 64,
      animate: true,
      focus: vi.fn(),
    };

    const { result } = renderHook(() => useStrataColumn(DisplayType.LEAF), {
      wrapper: ({ children }) => (
        <StrataColumnsContext.Provider
          value={api as unknown as StrataColumnsApi}
        >
          {children}
        </StrataColumnsContext.Provider>
      ),
    });
    result.current.focus();

    expect(result.current.column).toBe(slot);
    expect(result.current.offsetLeft).toBe(64);
    expect(result.current.animate).toBe(true);
    expect(api.columnFor).toHaveBeenCalledWith(DisplayType.LEAF);
    expect(api.focus).toHaveBeenCalledWith(DisplayType.LEAF);
  });

  it("has no place outside the columns", () => {
    const { result } = renderHook(() => useStrataColumn(DisplayType.LEAF));

    expect(result.current).toMatchObject({
      column: null,
      offsetLeft: 0,
      animate: false,
    });
    expect(() => result.current.focus()).not.toThrow();
  });
});
