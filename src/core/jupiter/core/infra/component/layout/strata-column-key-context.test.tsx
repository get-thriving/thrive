import { renderHook } from "@testing-library/react";
import { describe, expect, it } from "vitest";

import {
  StrataColumnKeyContext,
  useStrataColumnKey,
} from "#/core/infra/component/layout/strata-column-key-context";

describe("useStrataColumnKey", () => {
  it("is the column's key, or nothing outside a column", () => {
    expect(renderHook(() => useStrataColumnKey()).result.current).toBeNull();
    expect(
      renderHook(() => useStrataColumnKey(), {
        wrapper: ({ children }) => (
          <StrataColumnKeyContext.Provider value="m1">
            {children}
          </StrataColumnKeyContext.Provider>
        ),
      }).result.current,
    ).toBe("m1");
  });
});
